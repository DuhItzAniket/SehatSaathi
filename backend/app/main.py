from fastapi import FastAPI
from backend.app.contracts import SessionRequest
from backend.app.errors import RequestBoundary, install_errors


def create_app() -> FastAPI:
    app = FastAPI(title="SehatSaathi", version="0.1.0")
    install_errors(app)
    app.add_middleware(RequestBoundary)

    @app.get('/api/health')
    def health() -> dict:
        return {'status': 'ok'}

    return app


app = create_app()
