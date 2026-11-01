from uuid import uuid4
from urllib.parse import urlsplit
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from backend.app.sessions import SessionError


def error_response(code: str, status: int, retryable: bool = False) -> JSONResponse:
    return JSONResponse(status_code=status, content={
        'error_code': code, 'message_key': code, 'request_id': str(uuid4()), 'retryable': retryable,
    }, headers={'Cache-Control': 'no-store', 'X-Content-Type-Options':'nosniff', 'Referrer-Policy':'no-referrer', **({'Retry-After': '60'} if status == 429 else {})})


def install_errors(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        # FastAPI's default includes the submitted input. Never return that here.
        return error_response('invalid_request', 422)

    @app.exception_handler(SessionError)
    async def session_error(request: Request, exc: SessionError):
        return error_response(exc.code, exc.status, exc.status == 429)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        return error_response('not_found' if exc.status_code == 404 else 'request_failed', exc.status_code)


class RequestBoundary:
    def __init__(self, app, allowed_origins: tuple[str, ...] = ('http://127.0.0.1:5173', 'http://localhost:5173'), production=False, allowed_hosts=('localhost','127.0.0.1','testserver')):
        self.app, self.allowed_origins = app, allowed_origins
        self.production, self.allowed_hosts = production, frozenset(allowed_hosts)

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        headers = dict(scope['headers'])
        try:
            host = urlsplit('//'+headers.get(b'host',b'').decode('latin1')).hostname
        except ValueError:
            host = None
        if host not in self.allowed_hosts:
            return await error_response('host_denied',400)(scope,receive,send)
        origin = headers.get(b'origin', b'').decode('latin1')
        host_origin = scope.get('scheme', 'http')+'://'+headers.get(b'host', b'').decode('latin1')
        if origin and origin not in (*self.allowed_origins, host_origin):
            return await error_response('origin_denied', 403)(scope, receive, send)
        max_bytes = 4*1024*1024+65536 if scope['path'] == '/api/transcriptions' else 16384
        body = bytearray()
        while True:
            event = await receive()
            if event['type'] == 'http.disconnect':
                return
            body.extend(event.get('body', b''))
            if len(body) > max_bytes:
                return await error_response('payload_too_large', 413)(scope, receive, send)
            if not event.get('more_body', False):
                break
        sent = False
        async def bounded_receive():
            nonlocal sent
            if not sent:
                sent = True
                return {'type': 'http.request', 'body': bytes(body), 'more_body': False}
            return await receive()
        started = False
        async def safe_send(event):
            nonlocal started
            if event['type'] == 'http.response.start':
                started = True
                cache = b'public, max-age=31536000, immutable' if self.production and scope['path'].startswith('/assets/') and event['status'] in (200,304) else b'no-store'
                event['headers'] = [(key,value) for key,value in event.get('headers',[]) if key.lower()!=b'cache-control']+[
                    (b'cache-control', cache), (b'x-content-type-options', b'nosniff'),
                    (b'referrer-policy', b'no-referrer'), (b'permissions-policy', b'camera=(), geolocation=(self), microphone=(self)'),
                ]
                if self.production:
                    event['headers'] += [(b'content-security-policy',b"default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self' blob:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"),(b'x-frame-options',b'DENY')]
            await send(event)
        try:
            await self.app(scope, bounded_receive, safe_send)
        except Exception:
            if not started:
                await error_response('internal_error', 500, True)(scope, receive, send)
