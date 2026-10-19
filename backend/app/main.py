import asyncio
import hashlib
import os
from pathlib import Path
from contextlib import asynccontextmanager, suppress
from fastapi import FastAPI, Header, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from backend.app.contracts import SessionRequest, SessionResponse, TurnRequest, AnswerEnvelope
from backend.app.errors import RequestBoundary, install_errors
from backend.app.capabilities import get_capabilities
from backend.app.contracts import Capabilities, ErrorEnvelope
from backend.app.sessions import SessionStore, SessionError
from backend.app.answers import compose_local
from backend.app.speech_runtime import SpeechRuntime
from backend.app.speech_route import install_speech_route
from backend.app.scheme_screening import ScreeningRequest, ScreeningResponse, screen
from backend.app.scheme_discovery import DiscoveryRequest, DiscoveryResponse, discover


def create_app(speech_runtime=None, frontend_dir: Path | None = None) -> FastAPI:
    production = frontend_dir is not None
    if production and (not (frontend_dir/'index.html').is_file() or not (frontend_dir/'assets').is_dir()):
        raise RuntimeError('Build the frontend before starting the packaged app.')
    store = SessionStore()
    speech = speech_runtime or SpeechRuntime.from_environment()

    @asynccontextmanager
    async def lifespan(app):
        async def cleanup():
            while True:
                await asyncio.sleep(30)
                store.purge()
        task = asyncio.create_task(cleanup())
        yield
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task

    app = FastAPI(title="SehatSaathi", version="0.1.0", lifespan=lifespan, docs_url=None if production else '/docs', redoc_url=None if production else '/redoc', openapi_url=None if production else '/openapi.json', responses={code:{"model":ErrorEnvelope} for code in (401,403,404,409,413,422,429,500,503)})
    app.state.sessions = store
    install_errors(app)
    app.add_middleware(RequestBoundary,production=production,allowed_origins=() if production else ('http://127.0.0.1:5173','http://localhost:5173'),allowed_hosts=tuple(os.environ.get('SEHAT_ALLOWED_HOSTS','localhost,127.0.0.1,testserver').split(',')))

    @app.get('/api/health')
    def health() -> dict:
        return {'status': 'ok'}

    @app.get('/api/capabilities', response_model=Capabilities)
    def capabilities():
        return get_capabilities(speech)

    @app.get('/api/ready')
    def ready():
        return {'status': 'ready', 'profile': 'LOCAL_PREVIEW', 'clinical_ready': False, 'online_ready': speech.available()}

    @app.post('/api/sessions', response_model=SessionResponse, status_code=201)
    def create_session(request: SessionRequest):
        session, token = store.create(request.response_language)
        return SessionResponse(session_id=session.id, ownership_token=token, expires_in_seconds=store.ttl)

    def token_from(value: str | None) -> str | None:
        return value[7:] if value and value.startswith('Bearer ') and len(value) < 150 else None

    @app.delete('/api/sessions/{session_id}', status_code=204)
    def clear_session(session_id: str, authorization: str | None = Header(default=None)):
        store.delete(session_id, token_from(authorization))
        return Response(status_code=204)

    @app.post('/api/turns', response_model=AnswerEnvelope)
    def turn(request: TurnRequest, authorization: str | None = Header(default=None)):
        with store.lock:
            session = store.get(request.session_id, token_from(authorization))
            fingerprint = hashlib.sha256((request.text+'\0'+request.response_language+'\0'+request.input_mode).encode()).hexdigest()
            prior = session.turns.get(request.turn_id)
            if prior:
                if prior[0] != fingerprint:
                    raise SessionError('turn_conflict', 409)
                return prior[1].model_copy(update={'request_id': request.request_id})
            if len(session.turns) >= 64:
                raise SessionError('conversation_limit', 409)
            store.rate_limit(session)
            result = compose_local(request)
            session.language = request.response_language
            session.turns[request.turn_id] = (fingerprint, result)
            return result

    @app.post('/api/schemes/jsy-up-public/screen', response_model=ScreeningResponse)
    def screen_scheme(request: ScreeningRequest, authorization: str | None = Header(default=None)):
        with store.lock:
            session = store.get(request.session_id, token_from(authorization))
            store.rate_limit(session)
            # Stateless checks cannot retain or carry facts to another beneficiary.
            return screen(request)

    @app.post('/api/schemes/childbirth/discover', response_model=DiscoveryResponse)
    def discover_schemes(request: DiscoveryRequest, authorization: str | None = Header(default=None)):
        with store.lock:
            session = store.get(request.session_id, token_from(authorization))
            store.rate_limit(session)
            # Discovery stores neither the selected place nor person facts.
            return discover(request)

    install_speech_route(app,store,speech,token_from)
    if production:
        app.mount('/assets',StaticFiles(directory=frontend_dir/'assets'),name='assets')
        @app.get('/',include_in_schema=False)
        def home():
            return FileResponse(frontend_dir/'index.html')
        @app.get('/favicon.svg',include_in_schema=False)
        def favicon():
            return FileResponse(frontend_dir/'favicon.svg',media_type='image/svg+xml')
        @app.get('/indian-border.webp',include_in_schema=False)
        def border():
            return FileResponse(frontend_dir/'indian-border.webp',media_type='image/webp')
    return app


app = create_app(frontend_dir=Path(__file__).resolve().parents[2]/'frontend/dist' if os.environ.get('SEHAT_SERVE_FRONTEND')=='1' else None)
