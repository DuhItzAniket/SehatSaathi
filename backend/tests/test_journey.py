"""Integrated HTTP journey using the actual app and synthetic questions."""
from uuid import uuid4
from fastapi.testclient import TestClient
from backend.app.main import create_app
from backend.app.speech_runtime import SpeechRuntime


def test_local_journey_language_sources_unknown_and_clear():
    with TestClient(create_app(SpeechRuntime())) as client:
        session=client.post('/api/sessions',json={'response_language':'en'}).json()
        headers={'Authorization':'Bearer '+session['ownership_token']}
        def ask(text,language):
            return client.post('/api/turns',headers=headers,json={'request_id':str(uuid4()),'turn_id':str(uuid4()),'session_id':session['session_id'],'text':text,'response_language':language})
        help=ask('How does this work?','en')
        assert help.status_code==200 and 'microphone button' in help.json()['display_text']
        scheme=ask('Sarkari yojana','hi-en').json()
        assert scheme['response_language']=='hi-en'
        assert scheme['evidence_items'][0]['relationship']=='official_navigation'
        unknown=ask('Synthetic unknown topic','en').json()
        assert unknown['kind']=='insufficient_evidence' and unknown['evidence_items']==[]
        assert unknown['limitations']
        assert client.delete('/api/sessions/'+session['session_id'],headers=headers).status_code==204
        assert ask('How does this work?','en').status_code==401
