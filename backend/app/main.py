from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(title="SehatSaathi", version="0.1.0")

    @app.get('/api/health')
    def health() -> dict:
        return {'status': 'ok'}

    return app


app = create_app()
