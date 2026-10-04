import logging
from uuid import uuid4
from fastapi.testclient import TestClient
from backend.app.main import create_app
from backend.app.speech_runtime import SpeechRuntime


def test_private_validation_input_is_absent_from_errors_and_application_logs(caplog):
    app=create_app(SpeechRuntime())
    sentinel='SYNTHETIC_PRIVATE_SENTINEL_8347'
    with caplog.at_level(logging.INFO), TestClient(app) as client:
        response=client.post('/api/turns',json={'text':sentinel,'identity_number':sentinel})
    assert response.status_code==422
    assert sentinel not in response.text
    assert all(sentinel not in record.getMessage() for record in caplog.records)
    assert response.headers['cache-control'].startswith('no-store')


def test_oversized_and_cross_origin_bodies_have_safe_headers():
    with TestClient(create_app(SpeechRuntime())) as client:
        for response in (client.post('/api/turns',content=b'x'*16385),client.post('/api/sessions',headers={'Origin':'https://unrelated.example'},json={'response_language':'en'})):
            assert response.status_code in (403,413)
            assert response.headers['cache-control']=='no-store'
            assert response.headers['x-content-type-options']=='nosniff'
            assert response.headers['referrer-policy']=='no-referrer'


def test_cross_session_turn_and_delete_are_denied_without_disclosing_context():
    with TestClient(create_app(SpeechRuntime())) as client:
        one=client.post('/api/sessions',json={'response_language':'en'}).json()
        other=client.post('/api/sessions',json={'response_language':'en'}).json()
        payload={'request_id':str(uuid4()),'turn_id':str(uuid4()),'session_id':one['session_id'],'text':'How does this work?','response_language':'en'}
        own={'Authorization':'Bearer '+one['ownership_token']}
        assert client.post('/api/turns',headers=own,json=payload).status_code==200
        foreign={'Authorization':'Bearer '+other['ownership_token']}
        denied=client.post('/api/turns',headers=foreign,json=payload)
        assert denied.status_code==401 and 'display_text' not in denied.json()
        assert client.delete('/api/sessions/'+one['session_id'],headers=foreign).status_code==401
        assert client.post('/api/turns',headers=own,json=payload).status_code==200
