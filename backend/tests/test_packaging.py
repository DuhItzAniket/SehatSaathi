from pathlib import Path
from fastapi.testclient import TestClient
from backend.app.main import create_app
from backend.app.speech_runtime import SpeechRuntime


def test_packaged_app_separates_static_content_and_api(tmp_path):
    (tmp_path/'assets').mkdir()
    (tmp_path/'index.html').write_text('<html><h1>Synthetic static shell</h1></html>')
    (tmp_path/'assets'/'test-123.js').write_text('/* synthetic asset */')
    with TestClient(create_app(SpeechRuntime(),frontend_dir=tmp_path)) as client:
        home=client.get('/')
        assert home.status_code==200 and 'text/html' in home.headers['content-type']
        assert "connect-src 'self'" in home.headers['content-security-policy']
        assert home.headers['cache-control']=='no-store'
        assert home.headers['permissions-policy']=='camera=(), geolocation=(self), microphone=(self)'
        asset=client.get('/assets/test-123.js')
        assert asset.status_code==200 and 'immutable' in asset.headers['cache-control']
        assert client.get('/api/health').json()=={'status':'ok'}
        for path in ('/api/not-a-route','/.env','/backend/app/main.py','/docs','/openapi.json'):
            response=client.get(path)
            assert response.status_code==404 and response.json()['error_code']=='not_found'
            assert response.headers['cache-control']=='no-store'
        assert client.post('/api/sessions',headers={'Origin':'http://localhost:5173'},json={'response_language':'en'}).status_code==403
        assert client.get('/api/health',headers={'Host':'unrelated.example'}).status_code==400
