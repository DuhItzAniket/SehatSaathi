"""End-to-end voice-turn latency through POST /api/voice, the same path the phone uses.

For each language, a fixed synthetic question is synthesised once with the server's
own /api/tts (local voice), then sent N times as a voice turn with speak=true. We record
the server stage timings (done.timing_ms) and the client-side time to the transcript,
first token, first sentence audio and completion. Only aggregate timings are saved.

Usage: python eval/latency_eval.py --base http://127.0.0.1:8790 --runs 3 [--voice local|online]
"""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import subprocess
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = {  # AI-authored synthetic prompts
    'en': 'I have had fever and body pain for two days. What should I do?',
    'hi': 'मुझे दो दिन से बुखार और बदन दर्द है, मैं क्या करूँ?',
    'kn': 'ನನಗೆ ಎರಡು ದಿನದಿಂದ ಜ್ವರ ಮತ್ತು ಮೈ ಕೈ ನೋವು ಇದೆ, ನಾನು ಏನು ಮಾಡಬೇಕು?',
    'ta': 'எனக்கு இரண்டு நாளாக காய்ச்சல் மற்றும் உடல் வலி உள்ளது, நான் என்ன செய்ய வேண்டும்?',
    'te': 'నాకు రెండు రోజులుగా జ్వరం మరియు ఒళ్ళు నొప్పులు ఉన్నాయి, నేను ఏమి చేయాలి?',
}


def to_webm(audio: bytes) -> bytes:
    """Re-encode to the phone's MediaRecorder format (Opus in WebM)."""
    return subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', 'pipe:0', '-ac', '1', '-ar', '48000', '-c:a', 'libopus', '-b:a', '32k', '-f', 'webm', 'pipe:1'],
                          input=audio, capture_output=True, check=True).stdout


def voice_turn(base: str, audio: bytes, lang: str, voice: str) -> dict:
    marks: dict[str, float] = {}
    events: dict = {}
    start = time.perf_counter()
    files = {'audio': ('q.webm', audio, 'audio/webm')}
    data = {'language': lang, 'history': '[]', 'speak': 'true', 'voice': voice, 'screen': 'chat'}
    with requests.post(f'{base}/api/voice', files=files, data=data, stream=True, timeout=300) as resp:
        resp.raise_for_status()
        event, buf = None, []
        for raw in resp.iter_lines(decode_unicode=False):
            line = raw.decode('utf-8') if raw is not None else ''
            if line.startswith(':'):
                continue
            if line.startswith('event:'):
                event = line[6:].strip()
            elif line.startswith('data:'):
                buf.append(line[5:].strip())
            elif line == '' and event:
                now = time.perf_counter() - start
                key = {'transcript': 'transcript_s', 'token': 'first_token_s', 'sentence': 'first_audio_s', 'done': 'done_s'}.get(event)
                if key and key not in marks:
                    marks[key] = now
                body = json.loads('\n'.join(buf)) if buf else {}
                if event in ('transcript', 'done', 'error'):
                    events[event] = body
                if event == 'sentence':
                    events['sentences'] = events.get('sentences', 0) + 1
                event, buf = None, []
    return {'client': marks, 'server': (events.get('done') or {}).get('timing_ms', {}), 'error': events.get('error'),
            'transcript_ok': bool((events.get('transcript') or {}).get('text')), 'sentences': events.get('sentences', 0)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='http://127.0.0.1:8790')
    ap.add_argument('--runs', type=int, default=3)
    ap.add_argument('--voice', default='local')
    ap.add_argument('--languages', default='en,hi,kn,ta,te')
    ap.add_argument('--tag', default='')
    args = ap.parse_args()
    health = requests.get(f'{args.base}/api/health', timeout=30).json()
    out: dict = {'voice': args.voice, 'runs': args.runs, 'host': platform.node()[:0] or 'local-pc', 'server': {k: health.get(k) for k in ('llm', 'asr', 'tts')},
                 'note': 'Synthetic spoken questions (server TTS, re-encoded to Opus/WebM); one warm-up turn per language is excluded.', 'languages': {}}
    for lang in args.languages.split(','):
        tts = requests.post(f'{args.base}/api/tts', json={'text': QUESTIONS[lang], 'language': lang, 'voice': 'local'}, timeout=120)
        tts.raise_for_status()
        clip = to_webm(tts.content)
        voice_turn(args.base, clip, lang, args.voice)  # warm-up (model/route caches)
        runs = [voice_turn(args.base, clip, lang, args.voice) for _ in range(args.runs)]
        summary: dict = {'runs': len(runs), 'errors': sum(1 for r in runs if r['error']), 'transcript_ok': sum(r['transcript_ok'] for r in runs),
                         'mean_sentences': round(statistics.mean(r['sentences'] for r in runs), 1)}
        for key in ('transcript_s', 'first_token_s', 'first_audio_s', 'done_s'):
            vals = [r['client'][key] for r in runs if key in r['client']]
            if vals:
                summary[f'client_{key}_median'] = round(statistics.median(vals), 2)
                summary[f'client_{key}_max'] = round(max(vals), 2)
        for key in sorted({k for r in runs for k in r['server']}):
            vals = [r['server'][key] for r in runs if isinstance(r['server'].get(key), (int, float))]
            if vals:
                summary[f'server_{key}_ms_median'] = round(statistics.median(vals))
        out['languages'][lang] = summary
        print(lang, json.dumps(summary, ensure_ascii=False), flush=True)
    target = ROOT / 'eval' / 'results' / f"latency_voice_{args.voice}{('_' + args.tag) if args.tag else ''}.json"
    target.write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('saved', target.relative_to(ROOT))


if __name__ == '__main__':
    main()
