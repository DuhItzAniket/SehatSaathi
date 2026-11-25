"""Spoken language identification accuracy on the public FLEURS subset (en/hi/kn/ta/te).

Method A: Whisper language-ID probabilities restricted to the five languages (argmax).
Method B: as A, but when A's answer is Kannada/Tamil/Telugu, decode with IndicConformer in
          each of kn/ta/te and keep the language with the highest CTC confidence
          (Whisper often confuses the Dravidian languages with each other).

Runs on CPU so it does not disturb the GPU used by the live server. Only aggregate metrics
are saved (eval/results/lid_fleurs.json).

    .venv-ai/Scripts/python.exe eval/lid_eval.py [--n 40] [--model large-v3-turbo]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import wave
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
FLEURS = ROOT / "work" / "eval-data" / "fleurs"
CFG = {"en_us": "en", "hi_in": "hi", "kn_in": "kn", "ta_in": "ta", "te_in": "te"}
LANGS = ["en", "hi", "kn", "ta", "te"]
DRAVIDIAN = ["kn", "ta", "te"]


def read_wav(path: Path) -> np.ndarray:
    import subprocess

    raw = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", "16000",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--model", default="large-v3-turbo")
    args = ap.parse_args()

    from faster_whisper import WhisperModel

    from ai_server.asr import _load_indic_module

    whisper = WhisperModel(args.model, device="cpu", compute_type="int8", cpu_threads=8)
    indic = _load_indic_module().IndicASR()
    indic.load()

    rows = []
    for cfg, lang in CFG.items():
        manifest = FLEURS / cfg / "manifest.jsonl"
        items = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()][: args.n]
        for item in items:
            audio = read_wav(FLEURS / cfg / item["file"])
            t0 = time.perf_counter()
            _l, _p, probs = whisper.detect_language(audio[: 30 * 16000], vad_filter=True)
            lid_s = time.perf_counter() - t0
            sub = {c: p for c, p in probs if c in LANGS}
            total = sum(sub.values()) or 1.0
            sub = {c: p / total for c, p in sub.items()}
            a = max(sub, key=sub.get)
            b, conf, ic_s = a, {}, 0.0
            if a in DRAVIDIAN:
                t1 = time.perf_counter()
                for cand in DRAVIDIAN:
                    res = indic.transcribe_detailed(audio, cand)
                    conf[cand] = res.confidence or 0.0
                ic_s = time.perf_counter() - t1
                b = max(conf, key=conf.get)
            rows.append({"gold": lang, "a": a, "b": b, "p_top": round(sub[a], 3), "lid_s": lid_s, "ic_s": ic_s})
        print(cfg, "done", flush=True)

    def summary(key: str) -> dict:
        out = {}
        for lang in LANGS:
            sel = [r for r in rows if r["gold"] == lang]
            out[lang] = {"n": len(sel), "accuracy": round(sum(r[key] == lang for r in sel) / len(sel), 4),
                         "confusions": Counter(r[key] for r in sel if r[key] != lang).most_common(3)}
        out["overall"] = round(sum(r[key] == r["gold"] for r in rows) / len(rows), 4)
        return out

    result = {"dataset": "google/fleurs test (CC-BY-4.0), first %d sentences per language" % args.n,
              "whisper_model": args.model + " (cpu int8)", "indic": "IndicConformer-600M CTC confidence",
              "method_a_whisper_only": summary("a"), "method_b_whisper_plus_indic_confidence": summary("b"),
              "mean_lid_s_cpu": round(float(np.mean([r["lid_s"] for r in rows])), 3),
              "mean_indic_check_s": round(float(np.mean([r["ic_s"] for r in rows if r["ic_s"]] or [0])), 3)}
    target = ROOT / "eval" / "results" / "lid_fleurs.json"
    target.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k.startswith("method")}, ensure_ascii=False, indent=1))
    print("saved", target.relative_to(ROOT))


if __name__ == "__main__":
    main()
