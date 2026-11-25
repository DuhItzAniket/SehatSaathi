"""Benchmark the local TTS worker: load time, RAM, latency, real-time factor, sample WAVs.

All sentences below are SYNTHETIC test sentences written for this benchmark (general health
wording, not user data, not medical advice under review).

Steps
  1. For each language, a fresh process loads only that engine
     (``tts_worker.py --measure-load``) -> import / load / warm-up seconds and RSS.
  2. The full worker is started (all languages) on a spare port, /health is polled until
     ready -> total startup time and RSS with every model resident.
  3. Short (5-8 words) and medium (20-25 words) sentences per language: one warm request,
     then N timed requests (client wall time, median) -> latency and RTF.
  4. Round-trip sentences and mixed-input robustness sentences are synthesised and saved.

Outputs
  work/tts-samples/<lang>_*.wav, work/tts-samples/roundtrip_manifest.json,
  eval/results/tts_local.json (synthesis section; ASR CER is added by tts_roundtrip_asr.py)

Run with the TTS venv:
  .venv-tts/Scripts/python.exe speech_workers/bench_tts.py [--port 8795] [--runs 3]
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SAMPLES = ROOT / "work" / "tts-samples"
RESULTS = ROOT / "eval" / "results" / "tts_local.json"

SHORT = {
    "en": "Drink clean water and rest well.",
    "hi": "रोज़ साफ़ पानी पिएं और आराम करें।",
    "kn": "ಶುದ್ಧ ನೀರು ಕುಡಿಯಿರಿ ಮತ್ತು ಚೆನ್ನಾಗಿ ವಿಶ್ರಾಂತಿ ಪಡೆಯಿರಿ.",
    "ta": "சுத்தமான தண்ணீர் குடித்து நன்றாக ஓய்வு எடுங்கள்.",
    "te": "శుభ్రమైన నీళ్లు తాగండి మరియు బాగా విశ్రాంతి తీసుకోండి.",
}
MEDIUM = {
    "en": "If your child has a fever for more than three days, please visit the nearest health "
          "centre and ask the doctor for a blood test.",
    "hi": "अगर आपके बच्चे को तीन दिन से ज़्यादा बुखार है, तो कृपया नज़दीकी स्वास्थ्य केंद्र जाएं "
          "और डॉक्टर से खून की जांच करवाएं।",
    "kn": "ನಿಮ್ಮ ಮಗುವಿಗೆ ಮೂರು ದಿನಗಳಿಗಿಂತ ಹೆಚ್ಚು ಕಾಲ ಜ್ವರ ಇದ್ದರೆ, ತಡ ಮಾಡದೆ ದಯವಿಟ್ಟು ನಿಮ್ಮ ಹತ್ತಿರದ "
          "ಸರ್ಕಾರಿ ಆರೋಗ್ಯ ಕೇಂದ್ರಕ್ಕೆ ಹೋಗಿ ಅಲ್ಲಿನ ವೈದ್ಯರ ಬಳಿ ರಕ್ತ ಪರೀಕ್ಷೆ ಮಾಡಿಸಿ.",
    "ta": "உங்கள் குழந்தைக்கு மூன்று நாட்களுக்கு மேல் காய்ச்சல் இருந்தால், தாமதிக்காமல் தயவுசெய்து "
          "அருகிலுள்ள அரசு ஆரம்ப சுகாதார நிலையத்திற்குச் சென்று அங்குள்ள மருத்துவரிடம் இரத்தப் "
          "பரிசோதனை செய்து கொள்ளுங்கள்.",
    "te": "మీ బిడ్డకు మూడు రోజుల కంటే ఎక్కువ జ్వరం ఉంటే, ఆలస్యం చేయకుండా దయచేసి దగ్గరలోని ప్రభుత్వ "
          "ఆరోగ్య కేంద్రానికి వెళ్లి అక్కడి డాక్టర్ దగ్గర రక్త పరీక్ష చేయించుకోండి.",
}
EXTRA = {
    "en": [
        "Wash your hands with soap before eating food.",
        "Ayushman Bharat gives free treatment up to five lakh rupees for eligible families.",
        "If you have severe chest pain, call an ambulance immediately.",
    ],
    "hi": [
        "खाना खाने से पहले साबुन से हाथ धोएं।",
        "आयुष्मान भारत योजना में पात्र परिवारों को पाँच लाख रुपये तक मुफ्त इलाज मिलता है।",
        "सीने में तेज़ दर्द हो तो तुरंत एम्बुलेंस बुलाएं।",
    ],
    "kn": [
        "ಊಟ ಮಾಡುವ ಮೊದಲು ಸಾಬೂನಿನಿಂದ ಕೈ ತೊಳೆಯಿರಿ.",
        "ಆಯುಷ್ಮಾನ್ ಭಾರತ್ ಯೋಜನೆಯಲ್ಲಿ ಅರ್ಹ ಕುಟುಂಬಗಳಿಗೆ ಐದು ಲಕ್ಷ ರೂಪಾಯಿವರೆಗೆ ಉಚಿತ ಚಿಕಿತ್ಸೆ ಸಿಗುತ್ತದೆ.",
        "ಎದೆಯಲ್ಲಿ ತೀವ್ರ ನೋವು ಇದ್ದರೆ ತಕ್ಷಣ ಆಂಬ್ಯುಲೆನ್ಸ್ ಕರೆಯಿರಿ.",
    ],
    "ta": [
        "சாப்பிடுவதற்கு முன் சோப்பால் கைகளைக் கழுவுங்கள்.",
        "ஆயுஷ்மான் பாரத் திட்டத்தில் தகுதியான குடும்பங்களுக்கு ஐந்து லட்சம் ரூபாய் வரை இலவச சிகிச்சை கிடைக்கும்.",
        "நெஞ்சில் கடுமையான வலி இருந்தால் உடனே ஆம்புலன்ஸை அழைக்கவும்.",
    ],
    "te": [
        "భోజనానికి ముందు సబ్బుతో చేతులు కడుక్కోండి.",
        "ఆయుష్మాన్ భారత్ పథకంలో అర్హులైన కుటుంబాలకు ఐదు లక్షల రూపాయల వరకు ఉచిత చికిత్స లభిస్తుంది.",
        "ఛాతిలో తీవ్రమైన నొప్పి ఉంటే వెంటనే అంబులెన్స్ కోసం ఫోన్ చేయండి.",
    ],
}
# Robustness only (not scored): digits, Latin-script words, markdown, emoji, Hinglish.
MIXED = {
    "en": "**Tip:** Call 108 for an ambulance. PM-JAY covers ₹5,00,000 per family 🙂",
    "hi": "**सलाह:** बुखार 102°F से ज़्यादा हो तो Doctor से मिलें, या 104 पर call करें। PM-JAY में ₹5,00,000 तक cover है।",
    "hi_hinglish": "Aapko bukhar hai to paani zyada piyen aur 2 din mein doctor se milein.",
    "kn": "**ಸಲಹೆ:** ಜ್ವರ 3 ದಿನಕ್ಕಿಂತ ಹೆಚ್ಚು ಇದ್ದರೆ Doctor ಭೇಟಿ ಮಾಡಿ, ಅಥವಾ 104 ಗೆ call ಮಾಡಿ. PM-JAY ₹5,00,000 cover 🙂",
    "ta": "**குறிப்பு:** காய்ச்சல் 3 நாட்களுக்கு மேல் இருந்தால் Doctor-ஐ பாருங்கள் அல்லது 104 call செய்யுங்கள். PM-JAY ₹5,00,000 🙂",
    "te": "**సూచన:** జ్వరం 3 రోజులకు మించి ఉంటే Doctor ని కలవండి లేదా 104 కి call చేయండి. PM-JAY ₹5,00,000 🙂",
}


def roundtrip_sentences(lang: str) -> list[str]:
    return [SHORT[lang], MEDIUM[lang], *EXTRA[lang]]


def words(text: str) -> int:
    return len(text.split())


def post(port: int, text: str, lang: str, speed: float = 1.0, timeout: float = 300) -> tuple[bytes, dict, float]:
    body = json.dumps({"text": text, "language": lang, "speed": speed}).encode("utf-8")
    req = urllib.request.Request(f"http://127.0.0.1:{port}/synthesize", data=body,
                                 headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
        headers = {k: v for k, v in r.headers.items() if k.lower().startswith("x-tts")}
    return data, headers, time.perf_counter() - t0


def get_health(port: int) -> dict | None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=5) as r:
            return json.loads(r.read())
    except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
        return None


def wav_info(data: bytes) -> tuple[int, float]:
    import io

    with wave.open(io.BytesIO(data)) as w:
        return w.getframerate(), w.getnframes() / w.getframerate()


def measure_loads(py: str, langs: list[str], env: dict) -> dict:
    out = {}
    for lang in langs:
        proc = subprocess.run([py, "-X", "utf8", str(HERE / "tts_worker.py"), "--measure-load", lang],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
                              timeout=900)
        line = next((ln for ln in proc.stdout.splitlines() if ln.startswith("{")), None)
        out[lang] = json.loads(line) if line else {"error": f"exit {proc.returncode}"}
        print(f"load {lang}: {out[lang]}", flush=True)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8795)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--langs", default="en,hi,kn,ta,te")
    ap.add_argument("--skip-load", action="store_true")
    ap.add_argument("--en-engine", default=None, help="override SEHAT_TTS_EN_ENGINE for this run")
    ap.add_argument("--tag", default="", help="suffix for sample names / result section")
    ap.add_argument("--use-running", action="store_true", help="benchmark a worker already on --port")
    args = ap.parse_args()
    langs = [x for x in args.langs.split(",") if x]
    py = sys.executable
    env = dict(os.environ, SEHAT_TTS_LANGS=",".join(langs), SEHAT_TTS_PORT=str(args.port), PYTHONIOENCODING="utf-8")
    if args.en_engine:
        env["SEHAT_TTS_EN_ENGINE"] = args.en_engine
    SAMPLES.mkdir(parents=True, exist_ok=True)
    RESULTS.parent.mkdir(parents=True, exist_ok=True)

    loads = {} if args.skip_load else measure_loads(py, langs, env)

    proc = None
    t_start = time.perf_counter()
    if not args.use_running:
        proc = subprocess.Popen([py, "-X", "utf8", str(HERE / "tts_worker.py")], env=env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        health = None
        while time.perf_counter() - t_start < 900:
            health = get_health(args.port)
            if health and not health.get("loading") and (health.get("ready") or health.get("failed")):
                break
            time.sleep(1)
        startup_s = time.perf_counter() - t_start
        print("health:", json.dumps(health), flush=True)
        if not health or not health.get("languages"):
            print("worker did not become ready", file=sys.stderr)
            return 1

        perf: dict[str, dict] = {}
        manifest: list[dict] = []
        tag = f"_{args.tag}" if args.tag else ""
        for lang in langs:
            if lang not in health["languages"]:
                perf[lang] = {"error": health.get("failed", {}).get(lang, "not loaded")}
                continue
            row: dict = {"engine": health["engines"][lang], "voice": health["voices"][lang],
                         "sample_rate": health["sample_rates"][lang]}
            for kind, text in (("short", SHORT[lang]), ("medium", MEDIUM[lang])):
                post(args.port, text, lang)  # warm
                lat, audio_s, synth_ms = [], 0.0, []
                for _ in range(args.runs):
                    data, hdr, dt = post(args.port, text, lang)
                    lat.append(dt)
                    synth_ms.append(float(hdr.get("X-TTS-Synth-Ms", hdr.get("x-tts-synth-ms", 0))))
                    _, audio_s = wav_info(data)
                (SAMPLES / f"{lang}_{kind}{tag}.wav").write_bytes(data)
                med = statistics.median(lat)
                row[kind] = {"words": words(text), "chars": len(text), "audio_s": round(audio_s, 2),
                             "latency_s_median": round(med, 3), "latency_s_min": round(min(lat), 3),
                             "server_synth_ms_median": round(statistics.median(synth_ms)),
                             "rtf": round(med / audio_s, 3), "runs": args.runs}
            for i, text in enumerate(roundtrip_sentences(lang), 1):
                data, _, _ = post(args.port, text, lang)
                path = SAMPLES / f"{lang}_rt{i}{tag}.wav"
                path.write_bytes(data)
                manifest.append({"language": lang, "path": str(path.relative_to(ROOT)).replace("\\", "/"),
                                 "reference": text, "engine": row["engine"]})
            mixed_ok = {}
            for key, text in MIXED.items():
                if key.split("_")[0] != lang:
                    continue
                try:
                    data, hdr, _ = post(args.port, text, lang)
                    (SAMPLES / f"{key}_mixed{tag}.wav").write_bytes(data)
                    mixed_ok[key] = {"ok": True, "audio_s": round(wav_info(data)[1], 2)}
                except urllib.error.HTTPError as exc:
                    mixed_ok[key] = {"ok": False, "status": exc.code}
            row["mixed_input"] = mixed_ok
            # speed control sanity: 1.25x should be shorter than 1.0x
            d1, _, _ = post(args.port, SHORT[lang], lang, 1.0)
            d2, _, _ = post(args.port, SHORT[lang], lang, 1.25)
            row["speed_1_25_duration_ratio"] = round(wav_info(d2)[1] / wav_info(d1)[1], 3)
            perf[lang] = row
            print(lang, json.dumps({k: row[k] for k in ("short", "medium")}), flush=True)

        final = get_health(args.port) or health
        section = {
            "measured_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "hardware": "i7-14650HX (16C/24T), 16 GB RAM; inference on CPU",
            "device": final.get("device"), "threads": final.get("threads"),
            "worker_startup_s_all_languages": round(startup_s, 1),
            "worker_rss_mb_after_startup": health.get("rss_mb"),
            "worker_private_mb_after_startup": health.get("private_mb"),
            "worker_rss_mb_after_benchmark": final.get("rss_mb"),
            "worker_private_mb_after_benchmark": final.get("private_mb"),
            "memory_note": "rss = Windows working set (trimmed under memory pressure); private = committed "
                           "private bytes. Other agents' ASR evals, Ollama and the AI server were running.",
            "vocoders": final.get("vocoders"),
            "worker_load_seconds": final.get("load_seconds"),
            "per_language_isolated_load": loads,
            "per_language": perf,
            "latency_note": "client wall time over HTTP on 127.0.0.1, median of runs after one warm request; "
                            "RTF = latency / audio duration (lower is faster; <1 is faster than real time)",
            "sentences_note": "synthetic test sentences written for this benchmark (bench_tts.py)",
        }
        results = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
        if not loads:  # --skip-load: keep the isolated-load numbers of the previous run
            section["per_language_isolated_load"] = results.get(f"synthesis{tag}", {}).get("per_language_isolated_load", {})
        results[f"synthesis{tag}"] = section
        RESULTS.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        mpath = SAMPLES / f"roundtrip_manifest{tag}.json"
        mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print("wrote", RESULTS, "and", mpath, flush=True)
        return 0
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    sys.exit(main())
