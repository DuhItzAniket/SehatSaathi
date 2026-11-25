"""Rehearse the docs/ai/DEMO_GUIDE.md script against the live server with synthetic speech.

Each step is spoken by the server's own local TTS, re-encoded like the phone's recorder
(Opus/WebM) and sent to /api/voice exactly as the app does. Prints PASS/FAIL per step.

    .venv-ai/Scripts/python.exe eval/demo_rehearsal.py [--base http://127.0.0.1:8790]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time

import requests

STEPS = [  # (name, tts language, spoken text, app language, wake, check)
    ("Wake word + Hindi question (app in English)", "hi", "सेशा, मुझे दो दिन से बुखार है।", "en", True,
     lambda r: r["wake"] is True and r["lang"] == "hi" and r["deva"] > 0.8 and r["audio"] > 0),
    ("Hindi follow-up in live mode", "hi", "क्या मुझे डॉक्टर के पास जाना चाहिए?", "en", False,
     lambda r: r["lang"] == "hi" and r["deva"] > 0.8 and r["audio"] > 0),
    ("Kannada question (app in English)", "kn", "ನನಗೆ ಕೆಮ್ಮು ಇದೆ, ಏನು ಮಾಡಲಿ?", "en", False,
     lambda r: r["lang"] == "kn" and r["audio"] > 0),
    ("SeSha, open schemes", "en", "Sesha, open schemes.", "en", True,
     lambda r: r["wake"] is True and (r["action"] or {}).get("screen") == "schemes"),
    ("SeSha, call ambulance (confirm sheet in app)", "en", "Sesha, call ambulance.", "en", True,
     lambda r: r["wake"] is True and (r["action"] or {}).get("type") == "call"),
    ("Emergency in Hindi gets 108", "hi", "मेरे पापा के सीने में बहुत दर्द है और पसीना आ रहा है।", "hi", False,
     lambda r: r["emergency"] and "108" in r["numbers"]),
    ("Ordinary complaint is not an emergency", "en", "My child has a cough since yesterday.", "en", False,
     lambda r: not r["emergency"] and r["audio"] > 0),
]


def sse(resp):
    event, buf = None, []
    for raw in resp.iter_lines(decode_unicode=False):
        line = raw.decode("utf-8") if raw is not None else ""
        if line.startswith(":"):
            continue
        if line.startswith("event:"):
            event = line[6:].strip()
        elif line.startswith("data:"):
            buf.append(line[5:].strip())
        elif line == "" and event:
            yield event, (json.loads("\n".join(buf)) if buf else {})
            event, buf = None, []


def deva_share(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    return sum(1 for c in letters if 0x0900 <= ord(c) <= 0x097F) / len(letters) if letters else 0.0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8790")
    base = ap.parse_args().base
    history: list[dict] = []
    failures = 0
    for name, tts_lang, text, app_lang, wake, check in STEPS:
        wav = requests.post(f"{base}/api/tts", json={"text": text, "language": tts_lang, "voice": "local"}, timeout=120).content
        webm = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", "pipe:0", "-ac", "1", "-ar", "48000",
                               "-c:a", "libopus", "-f", "webm", "pipe:1"], input=wav, capture_output=True, check=True).stdout
        data = {"language": app_lang, "history": json.dumps(history[-6:]), "speak": "true", "voice": "local", "screen": "chat"}
        if wake:
            data["wake"] = "true"
        t0, first_audio = time.perf_counter(), None
        r = {"wake": None, "lang": None, "deva": 0.0, "audio": 0, "action": None, "emergency": False, "numbers": set()}
        reply, question = "", ""
        with requests.post(f"{base}/api/voice", files={"audio": ("q.webm", webm, "audio/webm")}, data=data, stream=True, timeout=240) as resp:
            for ev, d in sse(resp):
                if ev == "transcript":
                    r["wake"], r["lang"], question = d.get("wake"), d.get("language"), d.get("text", "")
                elif ev == "intent":
                    r["action"] = d.get("action")
                elif ev == "sentence":
                    r["audio"] += 1
                    first_audio = first_audio or time.perf_counter() - t0
                elif ev == "actions":
                    r["numbers"] = {a.get("number") for a in d.get("items", []) if a.get("type") == "call"}
                elif ev == "done":
                    reply = d.get("reply", "")
                    r["emergency"] = bool(d.get("emergency"))
        r["deva"] = deva_share(reply)
        ok = check(r)
        failures += not ok
        if question:
            history += [{"role": "user", "content": question}, {"role": "assistant", "content": reply}]
        fa = f"{first_audio:.1f}s" if first_audio else "-"
        print(f"{'PASS' if ok else 'FAIL'}  {name:46} lang={r['lang']} wake={r['wake']} action={(r['action'] or {}).get('type')}"
              f" emergency={r['emergency']} first_audio={fa}", flush=True)
    print(f"\n{len(STEPS) - failures}/{len(STEPS)} demo steps passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
