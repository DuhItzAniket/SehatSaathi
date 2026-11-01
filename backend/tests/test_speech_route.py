from datetime import datetime, timedelta, timezone
from uuid import uuid4
from fastapi.testclient import TestClient
import pytest
from backend.app.main import create_app
from backend.app.budget import BudgetLedger
from backend.app.media import InvalidAudio, ValidatedAudio
from backend.app.provider_policy import ProviderPolicy
from backend.app.speech_runtime import CHARGES, SpeechRuntime
from backend.app.transcriber import Transcript
from backend.tests.test_provider_policy import approval, TODAY
NOW=datetime.combine(TODAY,datetime.min.time(),timezone.utc)


class FakeTranscriber:
    calls=0
    on_call=None
    async def transcribe(self,data,mime,language):
        self.calls+=1
        assert data==b'normalized synthetic wav' and mime=='audio/wav'
        if self.on_call:self.on_call()
        return Transcript('Synthetic words to edit')


def setup(tmp_path,monkeypatch):
    monkeypatch.setattr('backend.app.speech_runtime.decoder_available',lambda:True)
    monkeypatch.setattr('backend.app.speech_route.validate_audio',lambda data,mime:ValidatedAudio(b'normalized synthetic wav',0.1))
    budget=BudgetLedger.arm(tmp_path/'speech.sqlite',{'groq_requests':5,'groq_audio_seconds':150},NOW+timedelta(days=1))
    adapter=FakeTranscriber()
    runtime=SpeechRuntime(ProviderPolicy(approvals=[approval()],trusted_evidence=['synthetic-preflight'],transcription_enabled=True),adapter,budget,clock=lambda:NOW)
    app=create_app(runtime)
    client=TestClient(app)
    session=client.post('/api/sessions',json={'response_language':'en'}).json()
    headers={'Authorization':'Bearer '+session['ownership_token'],'X-Session-Id':session['session_id'],'X-Attempt-Id':str(uuid4()),'X-Language':'hi-en','X-Voice-Consent':'yes','X-Disclosure-Version':'synthetic-v1','Content-Type':'audio/webm'}
    return app,client,headers,adapter,budget


def test_default_preview_never_advertises_cloud():
    client=TestClient(create_app(SpeechRuntime()))
    assert client.get('/api/capabilities').json()['transcription_enabled'] is False


def test_valid_owned_consented_transcription_is_editable_and_idempotent(tmp_path,monkeypatch):
    app,client,headers,adapter,budget=setup(tmp_path,monkeypatch)
    assert client.get('/api/capabilities').json()['transcription_enabled'] is True
    response=client.post('/api/transcriptions',headers=headers,content=b'synthetic upload')
    assert response.status_code==200
    assert response.json()['requires_confirmation'] is True
    assert response.json()['confidence'] is None
    assert client.post('/api/transcriptions',headers=headers,content=b'synthetic upload').json()==response.json()
    assert adapter.calls==1
    payload={'request_id':str(uuid4()),'turn_id':str(uuid4()),'session_id':headers['X-Session-Id'],'text':'Edited synthetic question','response_language':'hi-en','input_mode':'voice','transcript_confirmed':False}
    assert client.post('/api/turns',headers={'Authorization':headers['Authorization']},json=payload).status_code==422
    payload['transcript_confirmed']=True
    assert client.post('/api/turns',headers={'Authorization':headers['Authorization']},json=payload).status_code==200


@pytest.mark.parametrize('override,status',[({'Authorization':'Bearer wrong'},401),({'X-Voice-Consent':'no'},422),({'X-Disclosure-Version':'old'},403)])
def test_denied_requests_never_call_provider(tmp_path,monkeypatch,override,status):
    _,client,headers,adapter,budget=setup(tmp_path,monkeypatch)
    assert client.post('/api/transcriptions',headers={**headers,**override},content=b'synthetic upload').status_code==status
    assert adapter.calls==0 and budget.available(CHARGES,NOW)


def test_invalid_media_never_reaches_provider_or_spends_budget(tmp_path,monkeypatch):
    _,client,headers,adapter,budget=setup(tmp_path,monkeypatch)
    def invalid(*args):raise InvalidAudio('synthetic failure')
    monkeypatch.setattr('backend.app.speech_route.validate_audio',invalid)
    assert client.post('/api/transcriptions',headers=headers,content=b'bad media').status_code==422
    assert adapter.calls==0
    for _ in range(5):assert budget.reserve(str(uuid4()),CHARGES,NOW)


def test_session_cleared_during_provider_work_cannot_return_transcript(tmp_path,monkeypatch):
    app,client,headers,adapter,budget=setup(tmp_path,monkeypatch)
    adapter.on_call=lambda:app.state.sessions.delete(headers['X-Session-Id'],headers['Authorization'][7:])
    assert client.post('/api/transcriptions',headers=headers,content=b'synthetic upload').status_code==401
    assert adapter.calls==1

@pytest.mark.parametrize('language', ['en','hi','kn','hi-en'])
def test_multilingual_demo_requires_language_specific_current_consent(tmp_path,monkeypatch,language):
    _,client,headers,adapter,_=setup(tmp_path,monkeypatch)
    capabilities=client.get('/api/capabilities').json()
    assert language in capabilities['transcription_languages']
    assert capabilities['transcription_disclosures'][language]
    response=client.post('/api/transcriptions',headers={**headers,'X-Language':language},content=b'synthetic upload')
    assert response.status_code==200 and adapter.calls==1
