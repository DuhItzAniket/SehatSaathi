from fastapi import FastAPI
from backend.app.contracts import SessionRequest
from backend.app.errors import RequestBoundary, install_errors
from backend.app.capabilities import get_capabilities
from backend.app.contracts import Capabilities


def create_app() -> FastAPI:
    app = FastAPI(title="SehatSaathi", version="0.1.0")
    install_errors(app)
    app.add_middleware(RequestBoundary)

    @app.get('/api/health')
    def health() -> dict:
        return {'status': 'ok'}

    @app.get('/api/capabilities', response_model=Capabilities)
    def capabilities():
        return get_capabilities()

    @app.get('/api/ready')
    def ready():
        return {'status': 'ready', 'profile': 'LOCAL_PREVIEW', 'clinical_ready': False, 'online_ready': False}

    return app


app = create_app()
