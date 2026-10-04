import asyncio
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from backend.app.main import create_app
from backend.app.media import ValidatedAudio
from backend.app.speech_runtime import LocalSpeechRuntime, SpeechRuntime
from backend.app.transcriber import Transcript
from backend.tests.test_speech_route import FakeTranscriber


def local_setup(monkeypatch, adapter=None):
    monkeypatch.setattr('backend.app.speech_runtime.decoder_available', lambda: True)
    monkeypatch.setattr('backend.app.speech_route.validate_audio', lambda *_: ValidatedAudio(b'normalized synthetic wav', .1))
    adapter = adapter or FakeTranscriber()
    runtime = LocalSpeechRuntime(adapter, ready=True)
    client = TestClient(create_app(runtime))
    session = client.post('/api/sessions', json={'response_language': 'en'}).json()
    headers = {'Authorization': 'Bearer ' + session['ownership_token'], 'X-Session-Id': session['session_id'],
               'X-Attempt-Id': str(uuid4()), 'X-Language': 'en', 'X-Voice-Consent': 'yes',
               'X-Disclosure-Version': runtime.disclosure_version(), 'Content-Type': 'audio/webm'}
    return client, headers, adapter, runtime


def test_local_capabilities_and_idempotent_editable_transcript(monkeypatch):
    client, headers, adapter, runtime = local_setup(monkeypatch)
    capabilities = client.get('/api/capabilities').json()
    assert capabilities['transcription_mode'] == 'local'
    assert capabilities['transcription_languages'] == ['en']
    assert capabilities['transcription_provider'] == 'Local Whisper'
    assert capabilities['cloud_disclosure'] is None
    assert runtime.budget is None
    response = client.post('/api/transcriptions', headers=headers, content=b'synthetic upload')
    assert response.status_code == 200 and response.json()['requires_confirmation'] is True
    assert client.post('/api/transcriptions', headers=headers, content=b'synthetic upload').json() == response.json()
    assert adapter.calls == 1


@pytest.mark.parametrize('override,status', [({'X-Language': 'hi-en'}, 403), ({'X-Disclosure-Version': 'synthetic-groq-v1'}, 403), ({'X-Voice-Consent': 'no'}, 422), ({'Authorization': 'Bearer wrong'}, 401)])
def test_local_mode_still_requires_ownership_consent_and_supported_language(monkeypatch, override, status):
    client, headers, adapter, _ = local_setup(monkeypatch)
    assert client.post('/api/transcriptions', headers={**headers, **override}, content=b'synthetic upload').status_code == status
    assert adapter.calls == 0


def test_local_busy_rejects_without_starting_second_worker(monkeypatch):
    client, headers, adapter, runtime = local_setup(monkeypatch)
    assert runtime.capacity.acquire(blocking=False)
    try:
        assert client.post('/api/transcriptions', headers=headers, content=b'synthetic upload').status_code == 429
        assert adapter.calls == 0
    finally:
        runtime.capacity.release()


def test_clear_cancels_running_job_and_releases_capacity(monkeypatch):
    started, cancelled = Event(), Event()
    class Slow:
        async def transcribe(self, *_):
            started.set()
            try:
                await asyncio.sleep(10)
                return Transcript('Must not appear')
            finally:
                cancelled.set()
    client, headers, _, runtime = local_setup(monkeypatch, Slow())
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(client.post, '/api/transcriptions', headers=headers, content=b'synthetic upload')
        assert started.wait(3)
        assert client.delete('/api/sessions/' + headers['X-Session-Id'], headers={'Authorization': headers['Authorization']}).status_code == 204
        assert result.result(timeout=3).status_code == 401
    assert cancelled.is_set()
    assert runtime.capacity.acquire(blocking=False)
    runtime.capacity.release()


def test_local_configuration_requires_explicit_enable_and_successful_preflight(monkeypatch, tmp_path):
    monkeypatch.setenv('SEHAT_SPEECH_ENGINE', 'local-whisper')
    monkeypatch.setenv('SEHAT_LOCAL_SPEECH_PYTHON', str(tmp_path / 'python'))
    monkeypatch.setenv('SEHAT_LOCAL_SPEECH_MODEL', str(tmp_path))
    monkeypatch.setattr('backend.app.local_transcriber.LocalTranscriber.preflight', lambda _: True)
    monkeypatch.setattr('backend.app.speech_runtime.decoder_available', lambda: True)
    monkeypatch.setenv('SEHAT_ENABLE_TRANSCRIPTION', '0')
    assert SpeechRuntime.from_environment().available() is False
    monkeypatch.setenv('SEHAT_ENABLE_TRANSCRIPTION', '1')
    assert SpeechRuntime.from_environment().mode == 'local'
    assert SpeechRuntime.from_environment().available() is True
    monkeypatch.setattr('backend.app.local_transcriber.LocalTranscriber.preflight', lambda _: False)
    assert SpeechRuntime.from_environment().available() is False
    monkeypatch.setenv('SEHAT_SPEECH_ENGINE', 'unknown')
    assert SpeechRuntime.from_environment().available() is False
