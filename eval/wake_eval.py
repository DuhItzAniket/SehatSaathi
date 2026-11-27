"""Wake-word ("SeSha") detection rate through POST /api/voice with wake=true (synthetic speech).

Builds a varied synthetic set: local PC voices plus, when internet is available, Microsoft
neural voices (male and female, en-IN/hi-IN/kn-IN/ta-IN/te-IN), at 0.9x/1.0x/1.15x speed,
with and without background noise. Positive items: "SeSha" alone, "SeSha, <question>",
"Hey SeSha, <question>". Negative items: ordinary sentences. Only synthetic text is ever
synthesised; audio is cached under work/eval-data/wake/ (gitignored).

    .venv-ai/Scripts/python.exe eval/wake_eval.py [--base http://127.0.0.1:8790] [--no-online]
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import subprocess
import time
from collections import defaultdict
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "work" / "eval-data" / "wake"
WAKE = {"en": "Sesha", "hi": "सेशा", "kn": "ಸೇಶಾ", "ta": "சேஷா", "te": "శేషా"}
QUESTION = {
    "en": "I have had a fever since yesterday.",
    "hi": "मुझे दो दिन से बुखार है।",
    "kn": "ನನಗೆ ಎರಡು ದಿನದಿಂದ ಜ್ವರ ಇದೆ.",
    "ta": "எனக்கு இரண்டு நாளாக காய்ச்சல்.",
    "te": "నాకు రెండు రోజులుగా జ్వరం ఉంది.",
}
HEY = {"en": "Hey", "hi": "हे", "kn": "ಹೇ", "ta": "ஹே", "te": "హే"}
NEGATIVE = {
    "en": ["The market is closed today.", "My sister is coming home tomorrow."],
    "hi": ["आज बाज़ार बंद है।", "शाम को खाना जल्दी बनाना है।"],
    "kn": ["ಇವತ್ತು ಮಾರುಕಟ್ಟೆ ಮುಚ್ಚಿದೆ.", "ನಾಳೆ ಅಕ್ಕ ಮನೆಗೆ ಬರ್ತಾಳೆ."],
    "ta": ["இன்னைக்கு சந்தை மூடியிருக்கு.", "நாளைக்கு அக்கா வீட்டுக்கு வர்றா."],
    "te": ["ఈరోజు మార్కెట్ మూసి ఉంది.", "రేపు అక్క ఇంటికి వస్తుంది."],
}
EDGE_VOICES = {
    "en": ["en-IN-NeerjaNeural", "en-IN-PrabhatNeural"],
    "hi": ["hi-IN-SwaraNeural", "hi-IN-MadhurNeural"],
    "kn": ["kn-IN-SapnaNeural", "kn-IN-GaganNeural"],
    "ta": ["ta-IN-PallaviNeural", "ta-IN-ValluvarNeural"],
    "te": ["te-IN-ShrutiNeural", "te-IN-MohanNeural"],
}


def items() -> list[dict]:
    out = []
    for lang in WAKE:
        w, q = WAKE[lang], QUESTION[lang]
        out += [{"lang": lang, "text": f"{w}.", "kind": "wake_only", "wake": True},
                {"lang": lang, "text": f"{w}, {q}", "kind": "wake_question", "wake": True},
                {"lang": lang, "text": f"{HEY[lang]} {w}, {q}", "kind": "hey_wake", "wake": True}]
        out += [{"lang": lang, "text": t, "kind": "negative", "wake": False} for t in NEGATIVE[lang]]
    return out


def edge_tts(text: str, voice: str) -> bytes | None:
    try:
        import edge_tts
    except ImportError:
        return None

    async def run() -> bytes:
        buf = bytearray()
        async for chunk in edge_tts.Communicate(text, voice).stream():
            if chunk["type"] == "audio":
                buf.extend(chunk["data"])
        return bytes(buf)

    try:
        return asyncio.run(run())
    except Exception:  # noqa: BLE001 - no internet: skip online voices
        return None


def variants(audio: bytes) -> list[tuple[str, bytes]]:
    """Speed and noise variants, re-encoded like the phone's clip (16 kHz mono WAV)."""
    out = []
    for name, filt, noises in [("1.0x", "anull", (False,)), ("0.9x", "atempo=0.9", (True,)), ("1.15x", "atempo=1.15", (False,))]:
        for noise in noises:
            graph = f"[0:a]{filt},aresample=16000,aformat=channel_layouts=mono"
            cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", "pipe:0"]
            if noise:
                cmd += ["-f", "lavfi", "-i", "anoisesrc=color=pink:amplitude=0.02:sample_rate=16000"]
                graph += "[v];[1:a]aformat=channel_layouts=mono[n];[v][n]amix=inputs=2:duration=first:normalize=0"
            cmd += ["-filter_complex", graph, "-ar", "16000", "-ac", "1", "-f", "wav", "pipe:1"]
            out.append((f"{name}{'+noise' if noise else ''}",
                        subprocess.run(cmd, input=audio, capture_output=True, check=True).stdout))
    return out


def check(base: str, wav: bytes, app_lang: str) -> dict:
    with requests.post(f"{base}/api/voice", files={"audio": ("w.wav", wav, "audio/wav")},
                       data={"language": app_lang, "history": "[]", "speak": "false", "voice": "local",
                             "screen": "chat", "wake": "true"}, stream=True, timeout=180) as r:
        for raw in r.iter_lines(decode_unicode=False):
            line = raw.decode("utf-8") if raw else ""
            if line.startswith("data:") and '"wake"' in line:
                d = json.loads(line[5:])
                return {"wake": bool(d.get("wake")), "text": d.get("text", ""), "lang": d.get("language")}
    return {"wake": False, "text": "", "lang": None}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8790")
    ap.add_argument("--no-online", action="store_true")
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    rows = []
    for it in items():
        voices = [("local", None)] + ([] if args.no_online else [("edge", v) for v in EDGE_VOICES[it["lang"]]])
        for source, voice in voices:
            key = hashlib.sha1(f"{source}|{voice}|{it['text']}".encode()).hexdigest()[:16]
            path = CACHE / f"{key}.audio"
            if path.exists():
                audio = path.read_bytes()
            elif source == "local":
                r = requests.post(f"{args.base}/api/tts", json={"text": it["text"], "language": it["lang"], "voice": "local"}, timeout=120)
                audio = r.content if r.ok else b""
            else:
                audio = edge_tts(it["text"], voice) or b""
            if not audio:
                continue
            path.write_bytes(audio)
            for vname, wav in variants(audio):
                for app_lang in sorted({it["lang"], "en"}):
                    res = check(args.base, wav, app_lang)
                    rows.append({**it, "source": source, "voice": voice or "pc", "variant": vname, "app_lang": app_lang,
                                 "detected": res["wake"], "heard": res["text"][:60]})
        print(it["lang"], it["kind"], "done", flush=True)
    summary: dict = {"n": len(rows), "by_kind": {}, "by_lang": {}, "by_source": {}}
    for key in ("kind", "lang", "source"):
        groups = defaultdict(list)
        for r in rows:
            groups[r[key]].append(r)
        target = summary[f"by_{key}"]
        for g, rs in groups.items():
            pos = [r for r in rs if r["wake"]]
            neg = [r for r in rs if not r["wake"]]
            target[g] = {"positives": len(pos), "detected": round(sum(r["detected"] for r in pos) / len(pos), 4) if pos else None,
                         "negatives": len(neg), "false_wakes": round(sum(r["detected"] for r in neg) / len(neg), 4) if neg else None}
    pos = [r for r in rows if r["wake"]]
    neg = [r for r in rows if not r["wake"]]
    summary["overall_detection"] = round(sum(r["detected"] for r in pos) / max(1, len(pos)), 4)
    summary["overall_false_wake"] = round(sum(r["detected"] for r in neg) / max(1, len(neg)), 4)
    summary["note"] = "Synthetic speech (PC voices + Microsoft neural voices), speed and pink-noise variants; not human recordings."
    tag = f"_{args.tag}" if args.tag else ""
    (ROOT / "eval" / "results" / f"wake_eval{tag}.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (ROOT / "work" / f"wake_misses{tag}.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows if r["detected"] != r["wake"]) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("overall_detection", "overall_false_wake", "by_kind", "by_lang", "by_source")}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
