from fastapi.testclient import TestClient
from backend.app.main import create_app


def test_capabilities_do_not_promise_unconfigured_features():
    with TestClient(create_app()) as client:
        data = client.get('/api/capabilities').json()
        assert [x['id'] for x in data['languages']] == ['en', 'hi-en', 'kn', 'hi']
        assert data['text_enabled'] is True
        assert not any(data[k] for k in ('transcription_enabled', 'generation_enabled', 'clinical_rules_enabled'))
        assert data['transcription_provider'] is None
        assert client.get('/api/ready').json()['clinical_ready'] is False
