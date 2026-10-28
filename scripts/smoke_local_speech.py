"""Optional Windows synthetic smoke: no microphone, cloud request or private words."""
import argparse
import asyncio
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import wave
from urllib.parse import urlparse
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.local_transcriber import LocalTranscriber
from backend.app.media import validate_audio
from backend.app.transcriber import SpeechFailure


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--worker-python', type=Path, required=True)
    parser.add_argument('--base-url', help='Optional loopback app URL for the owned HTTP journey')
    args = parser.parse_args()
    if os.name != 'nt':
        raise SystemExit('This sample generator uses Windows System.Speech. Core worker tests are portable.')
    path = ROOT / 'work/synthetic-app-help.wav'
    path.parent.mkdir(exist_ok=True)
    # Fixed command text; the path is data in an environment variable, never shell code.
    command = """$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $synth.SetOutputToWaveFile($env:SEHAT_SYNTHETIC_SAMPLE_OUTPUT)
    $synth.Speak('How does this app work? I want to type a question.')
} finally { $synth.Dispose() }
"""
    subprocess.run(['powershell.exe', '-NoProfile', '-Command', command], check=True,
                   stdout=subprocess.DEVNULL, timeout=20, creationflags=subprocess.CREATE_NO_WINDOW,
                   env={**os.environ, 'SEHAT_SYNTHETIC_SAMPLE_OUTPUT': str(path)})
    adapter = LocalTranscriber(args.worker_python, ROOT / 'data/models/whisper-tiny')
    assert adapter.preflight(), 'Local worker preflight failed'
    audio = validate_audio(path.read_bytes(), 'audio/wav')
    start = time.monotonic()
    result = asyncio.run(adapter.transcribe(audio.wav_bytes, 'audio/wav', 'en'))
    elapsed = round(time.monotonic() - start, 3)
    expected = 'How does this app work? I want to type a question.'
    assert result.text == expected, 'Synthetic transcript differed; inspect locally before claiming success'
    silence = io.BytesIO()
    with wave.open(silence, 'wb') as target:
        target.setnchannels(1)
        target.setsampwidth(2)
        target.setframerate(16000)
        target.writeframes(b'\0' * 64000)
    try:
        asyncio.run(adapter.transcribe(silence.getvalue(), 'audio/wav', 'en'))
    except SpeechFailure:
        pass
    else:
        raise AssertionError('Silence produced a transcript')
    report = {'sample': 'Windows synthetic app-help speech', 'spoken_samples': 1,
              'exact_text_match': True, 'audio_seconds': audio.seconds,
              'worker_seconds': elapsed, 'silence_rejected': True,
              'human_accuracy_evaluated': False}
    if args.base_url:
        url = urlparse(args.base_url)
        if url.scheme != 'http' or url.hostname not in {'localhost', '127.0.0.1'} or url.username or url.password or url.path not in {'', '/'} or url.query or url.fragment:
            raise SystemExit('Only an HTTP loopback app URL is allowed for this synthetic smoke.')
        import httpx
        with httpx.Client(base_url=args.base_url, timeout=35, trust_env=False) as client:
            capabilities = client.get('/api/capabilities').json()
            assert capabilities['transcription_enabled'] and capabilities['transcription_mode'] == 'local'
            assert capabilities['transcription_languages'] == ['en']
            session = client.post('/api/sessions', json={'response_language': 'en'}).json()
            auth = {'Authorization': 'Bearer ' + session['ownership_token']}
            headers = {**auth, 'X-Session-Id': session['session_id'], 'X-Attempt-Id': str(uuid4()),
                       'X-Language': 'en', 'X-Voice-Consent': 'yes',
                       'X-Disclosure-Version': capabilities['disclosure_version'], 'Content-Type': 'audio/wav'}
            try:
                start = time.monotonic()
                response = client.post('/api/transcriptions', headers=headers, content=audio.wav_bytes)
                report['http_seconds'] = round(time.monotonic() - start, 3)
                assert response.status_code == 200
                assert response.json()['text'] == expected and response.json()['requires_confirmation'] is True
                assert client.post('/api/transcriptions', headers=headers, content=audio.wav_bytes).json() == response.json()
                payload = {'request_id': str(uuid4()), 'turn_id': str(uuid4()), 'session_id': session['session_id'],
                           'text': 'How does this work?', 'input_mode': 'voice', 'response_language': 'en', 'transcript_confirmed': False}
                assert client.post('/api/turns', headers=auth, json=payload).status_code == 422
                payload['transcript_confirmed'] = True
                answer = client.post('/api/turns', headers=auth, json=payload)
                help_text = json.loads((ROOT / 'data/locales/en.json').read_text(encoding='utf-8'))['answers']['help']
                assert answer.status_code == 200 and answer.json()['display_text'] == help_text
                report['http_owned_review_and_confirmation'] = True
            finally:
                assert client.delete('/api/sessions/' + session['session_id'], headers=auth).status_code == 204
            assert client.post('/api/transcriptions', headers=headers, content=audio.wav_bytes).status_code == 401
            report['cleared_session_rejected'] = True
    print(json.dumps(report))


if __name__ == '__main__':
    main()
