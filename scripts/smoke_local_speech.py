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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.local_transcriber import LocalTranscriber
from backend.app.media import validate_audio
from backend.app.transcriber import SpeechFailure


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--worker-python', type=Path, required=True)
    args = parser.parse_args()
    if os.name != 'nt':
        raise SystemExit('This sample generator uses Windows System.Speech. Core worker tests are portable.')
    path = ROOT / 'work/synthetic-app-help.wav'
    path.parent.mkdir(exist_ok=True)
    # Fixed command text; the path is data in an environment variable, never shell code.
    command = """+$ErrorActionPreference = 'Stop'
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
    print(json.dumps({'sample': 'Windows synthetic app-help speech', 'spoken_samples': 1,
                      'exact_text_match': True, 'audio_seconds': audio.seconds,
                      'worker_seconds': elapsed, 'silence_rejected': True,
                      'human_accuracy_evaluated': False}))


if __name__ == '__main__':
    main()
