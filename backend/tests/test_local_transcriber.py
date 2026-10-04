import asyncio
import json
from pathlib import Path
import sys

import pytest
from backend.app.local_transcriber import LocalTranscriber, verify_model, worker_environment
from backend.app.transcriber import SpeechFailure


def worker(tmp_path, monkeypatch, code, timeout=5):
    path = tmp_path / 'synthetic_worker.py'
    path.write_text(code, encoding='utf-8')
    monkeypatch.setattr('backend.app.local_transcriber.WORKER', path)
    return LocalTranscriber(Path(sys.executable), tmp_path, timeout=timeout)


def test_valid_fragmented_worker_output(tmp_path, monkeypatch):
    adapter = worker(tmp_path, monkeypatch, "import sys,time\nsys.stdin.buffer.read()\nsys.stdout.write('{\"text\":');sys.stdout.flush();time.sleep(.05)\nsys.stdout.write('\"Synthetic help\",\"language\":\"en\"}')")
    result = asyncio.run(adapter.transcribe(b'synthetic wav', 'audio/wav', 'en'))
    assert result.text == 'Synthetic help' and result.language == 'en'


@pytest.mark.parametrize('payload', ['{}', '[]', '{"text":"","language":"en"}', '{"text":"Synthetic","language":"hi"}', 'x' * 20000])
def test_unusable_output_is_never_returned(tmp_path, monkeypatch, payload):
    adapter = worker(tmp_path, monkeypatch, f'import sys\nsys.stdin.buffer.read()\nsys.stdout.write({payload!r})')
    with pytest.raises(SpeechFailure):
        asyncio.run(adapter.transcribe(b'synthetic wav', 'audio/wav', 'en'))


def test_timeout_kills_worker_before_it_can_write_marker(tmp_path, monkeypatch):
    marker = tmp_path / 'should_not_exist'
    adapter = worker(tmp_path, monkeypatch, f'import time,pathlib\ntime.sleep(2)\npathlib.Path({str(marker)!r}).touch()', timeout=.15)
    async def run():
        with pytest.raises(SpeechFailure):
            await adapter.transcribe(b'synthetic wav', 'audio/wav', 'en')
        await asyncio.sleep(2.1)
    asyncio.run(run())
    assert not marker.exists()


def test_cancellation_kills_worker(tmp_path, monkeypatch):
    marker = tmp_path / 'should_not_exist'
    adapter = worker(tmp_path, monkeypatch, f'import time,pathlib\ntime.sleep(2)\npathlib.Path({str(marker)!r}).touch()')
    async def run():
        task = asyncio.create_task(adapter.transcribe(b'synthetic wav', 'audio/wav', 'en'))
        await asyncio.sleep(.15)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        await asyncio.sleep(2.1)
    asyncio.run(run())
    assert not marker.exists()


def test_unconfigured_language_never_starts_worker(tmp_path, monkeypatch):
    adapter = LocalTranscriber(tmp_path / 'missing-python', tmp_path)
    with pytest.raises(SpeechFailure):
        asyncio.run(adapter.transcribe(b'synthetic wav', 'audio/wav', 'hi-en'))


def test_preflight_rejects_tampered_artifact(tmp_path, monkeypatch):
    manifest = tmp_path / 'manifest.json'
    manifest.write_text(json.dumps({'files': [{'name': 'model.bin', 'bytes': 3, 'sha256': '0' * 64}]}))
    monkeypatch.setattr('backend.app.local_transcriber.MANIFEST', manifest)
    (tmp_path / 'model.bin').write_bytes(b'bad')
    with pytest.raises(ValueError):
        verify_model(tmp_path)
    assert LocalTranscriber(Path(sys.executable), tmp_path).preflight() is False


def test_worker_does_not_inherit_secrets(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'synthetic-secret')
    monkeypatch.setenv('HF_TOKEN', 'synthetic-secret')
    env = worker_environment()
    assert 'GROQ_API_KEY' not in env and 'HF_TOKEN' not in env
    assert env['HF_HUB_OFFLINE'] == '1'
