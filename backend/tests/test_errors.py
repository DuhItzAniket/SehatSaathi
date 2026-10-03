from fastapi.testclient import TestClient
from backend.app.main import create_app
from backend.app.contracts import SessionRequest


def test_validation_never_echoes_submitted_data():
    app = create_app()
    @app.post('/api/test-boundary')
    def boundary(request: SessionRequest):
        return request
    with TestClient(app) as client:
        r = client.post('/api/test-boundary', json={'response_language': 'private synthetic text'})
        assert r.status_code == 422
        assert 'private synthetic text' not in r.text
        assert r.json()['error_code'] == 'invalid_request'
        assert 'no-store' in r.headers['cache-control']


def test_origin_and_body_limits():
    with TestClient(create_app()) as client:
        assert client.post('/api/test', content='a'*16385).status_code == 413
        assert client.post('/api/test', headers={'Origin':'https://unknown.example'}).status_code == 403
        r = client.get('/api/missing')
        assert r.status_code == 404
        assert r.json()['error_code'] == 'not_found'
