from uuid import uuid4
from fastapi.testclient import TestClient
from backend.app.main import create_app


def setup(client, language='en'):
    s = client.post('/api/sessions', json={'response_language':language}).json()
    h = {'Authorization':'Bearer '+s['ownership_token']}
    payload = dict(session_id=s['session_id'], request_id=str(uuid4()), turn_id=str(uuid4()),
                   text='How does this work?', response_language=language)
    return s,h,payload


def test_text_journey_retry_and_clear():
    with TestClient(create_app()) as client:
        s,h,p = setup(client)
        first = client.post('/api/turns', headers=h, json=p)
        assert first.status_code == 200
        p['request_id'] = str(uuid4())
        again = client.post('/api/turns', headers=h, json=p)
        assert again.json()['answer_id'] == first.json()['answer_id']
        assert again.json()['request_id'] == p['request_id']
        p['text'] = 'different content'
        assert client.post('/api/turns', headers=h, json=p).status_code == 409
        assert client.delete('/api/sessions/'+s['session_id'], headers=h).status_code == 204
        assert client.post('/api/turns', headers=h, json=p).status_code == 401


def test_cross_session_and_unconfirmed_voice():
    with TestClient(create_app()) as client:
        s,h,p = setup(client)
        _,other,_ = setup(client)
        assert client.post('/api/turns', headers=other, json=p).status_code == 401
        p.update(input_mode='voice', transcript_confirmed=False)
        assert client.post('/api/turns', headers=h, json=p).status_code == 422


def test_hinglish_request_stays_hinglish():
    with TestClient(create_app()) as client:
        _,h,p = setup(client, 'hi-en')
        p['text'] = 'Yeh kaise kaam karta hai?'
        answer = client.post('/api/turns', headers=h, json=p).json()
        assert answer['response_language'] == 'hi-en'
        assert 'Bhejein' in answer['display_text']
