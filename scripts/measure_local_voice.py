"""Measure fixed synthetic English processing stages on this Windows laptop."""
import argparse
import asyncio
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.answers import compose_local
from backend.app.contracts import TurnRequest
from backend.app.local_transcriber import LocalTranscriber
from backend.app.media import validate_audio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--samples', type=int, default=20)
    args = parser.parse_args()
    if os.name != 'nt' or not 2 <= args.samples <= 30:
        parser.error('Windows is required; choose 2-30 samples.')
    path = ROOT / 'work/synthetic-latency.wav'
    path.parent.mkdir(exist_ok=True)
    command = """$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Speech
$synth=New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $synth.SetOutputToWaveFile($env:SEHAT_LATENCY_SAMPLE)
    $synth.Speak('How does this app work? I want to type a question.')
} finally { $synth.Dispose() }
"""
    subprocess.run(['powershell.exe', '-NoProfile', '-Command', command], check=True,
                   timeout=20, stdout=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW,
                   env={**os.environ, 'SEHAT_LATENCY_SAMPLE': str(path)})
    raw = path.read_bytes()
    adapter = LocalTranscriber(ROOT / 'work/local-speech-venv/Scripts/python.exe', ROOT / 'data/models/whisper-tiny')
    start = time.perf_counter()
    assert adapter.preflight(), 'Local speech preflight failed'
    preflight = time.perf_counter() - start
    rows = []
    expected = 'How does this app work? I want to type a question.'
    for index in range(args.samples):
        start = time.perf_counter()
        audio = validate_audio(raw, 'audio/wav')
        decoded = time.perf_counter()
        transcript = asyncio.run(adapter.transcribe(audio.wav_bytes, 'audio/wav', 'en'))
        recognized = time.perf_counter()
        assert transcript.text == expected, f'Synthetic recognition mismatch at sample {index + 1}'
        answer = compose_local(TurnRequest(request_id=str(uuid4()), turn_id=str(uuid4()),
            session_id='synthetic-latency-session', text=transcript.text, input_mode='voice',
            response_language='en', transcript_confirmed=True))
        assert answer.kind == 'answer' and answer.display_text
        finished = time.perf_counter()
        rows.append({'validation_s': decoded-start, 'worker_s': recognized-decoded,
                     'composition_s': finished-recognized, 'processing_total_s': finished-start})
    def summary(values):
        ordered = sorted(values)
        return {'p50_s': round(ordered[math.ceil(len(ordered)*.50)-1], 4),
                'p95_s': round(ordered[math.ceil(len(ordered)*.95)-1], 4),
                'max_s': round(max(ordered), 4)}
    report = {
        'recorded_at_utc': datetime.now(timezone.utc).isoformat(),
        'samples': len(rows), 'exact_synthetic_matches': len(rows),
        'audio_seconds': audio.seconds, 'sample_sha256': hashlib.sha256(raw).hexdigest(),
        'preflight_s': round(preflight, 4),
        'percentile_method': 'nearest rank; all successful samples, no discarded warm-up',
        'stages': {key: summary([row[key] for row in rows]) for key in rows[0]},
        'first_call_s': {key: round(value, 4) for key, value in rows[0].items()},
        'subsequent_worker': summary([row['worker_s'] for row in rows[1:]]),
        'process_behavior': 'Fresh worker/model load per request; OS disk cache may be warm even for first call',
        'excluded': ['recording duration', 'human transcript review', 'HTTP transport', 'browser render', 'TTS playback'],
        'not_measured': ['cold machine/cache', 'phone/network latency', 'human speech accuracy', 'cloud inference'],
    }
    (ROOT / 'work/voice-latency.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
