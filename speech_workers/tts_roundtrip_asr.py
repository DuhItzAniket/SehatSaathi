"""TTS intelligibility by ASR round trip: synthesised WAV -> ASR -> CER against the input text.

Reads work/tts-samples/roundtrip_manifest[_tag].json written by bench_tts.py (synthetic
sentences), transcribes every WAV with faster-whisper large-v3 and, for hi/kn/ta/te, with the
local IndicConformer-600M worker (speech_workers/indic_asr.py), then stores CER in
eval/results/tts_local.json under "roundtrip_asr[_tag]".

Only aggregate numbers are printed or saved; hypotheses are not written anywhere.

Normalisation before CER (same for reference and hypothesis): Unicode NFC, lower case,
punctuation/symbols and zero-width characters removed, whitespace collapsed; Hindi nukta
dropped and chandrabindu folded into anusvara; digits in a hypothesis are spelt out with the
worker's own number words (tts_text.number_words) so "5" and "five" are not counted as errors.
CER is reported with word spaces kept and with all spaces removed.

Run with the AI venv (faster-whisper, jiwer, onnxruntime):
  .venv-ai/Scripts/python.exe speech_workers/tts_roundtrip_asr.py [--tag kokoro] [--device cuda]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
RESULTS = ROOT / "eval" / "results" / "tts_local.json"
SAMPLES = ROOT / "work" / "tts-samples"

_ZW = dict.fromkeys(map(ord, "​‌‍‎‏﻿ "), " ")


def spell_digits(text: str, lang: str) -> str:
    from tts_text import _en_words, number_words

    def repl(m: re.Match[str]) -> str:
        n = int(m.group(0).replace(",", ""))
        return f" {_en_words(n) if lang == 'en' else number_words(n, lang)} "

    return re.sub(r"\d[\d,]*", repl, text)


def normalise(text: str, lang: str, hypothesis: bool = False) -> str:
    text = unicodedata.normalize("NFC", text).translate(_ZW)
    if hypothesis:
        text = spell_digits(text, lang)
    text = text.lower()
    if lang == "hi":
        text = unicodedata.normalize("NFD", text).replace("़", "")
        text = unicodedata.normalize("NFC", text).replace("ँ", "ं")
    text = "".join(" " if unicodedata.category(ch)[0] in "PSZ" else ch for ch in text)
    text = text.replace("-", " ")
    return re.sub(r"\s+", " ", text).strip()


def cer_pair(ref: str, hyp: str, lang: str) -> tuple[float, float]:
    import jiwer

    r, h = normalise(ref, lang), normalise(hyp, lang, hypothesis=True)
    with_space = jiwer.cer(r, h) if r else 0.0
    r2, h2 = r.replace(" ", ""), h.replace(" ", "")
    no_space = jiwer.cer(r2, h2) if r2 else 0.0
    return float(with_space), float(no_space)


def load_whisper(device: str):
    if device == "cuda":
        import torch  # noqa: F401 - only to locate the CUDA DLLs shipped with torch

        lib = Path(torch.__file__).parent / "lib"
        if hasattr(os, "add_dll_directory") and lib.exists():
            os.add_dll_directory(str(lib))
    from faster_whisper import WhisperModel

    compute = "float16" if device == "cuda" else "int8"
    return WhisperModel("large-v3", device=device, compute_type=compute, cpu_threads=8)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--no-indic", action="store_true")
    args = ap.parse_args()
    tag = f"_{args.tag}" if args.tag else ""
    manifest = json.loads((SAMPLES / f"roundtrip_manifest{tag}.json").read_text(encoding="utf-8"))

    import numpy as np  # noqa: F401
    from indic_asr import load_audio_file

    t0 = time.perf_counter()
    whisper = load_whisper(args.device)
    print(f"whisper large-v3 loaded on {args.device} in {time.perf_counter() - t0:.1f}s", flush=True)
    scores: dict[str, dict[str, list]] = {}
    for item in manifest:
        lang = item["language"]
        audio = load_audio_file(ROOT / item["path"])
        segs, _ = whisper.transcribe(audio, language=lang, beam_size=5, temperature=0.0,
                                     condition_on_previous_text=False, vad_filter=False)
        hyp = " ".join(s.text for s in segs)
        c, cn = cer_pair(item["reference"], hyp, lang)
        scores.setdefault(lang, {}).setdefault("whisper_large_v3", []).append((c, cn))
    del whisper

    indic_langs = sorted({m["language"] for m in manifest} & {"hi", "kn", "ta", "te"})
    if indic_langs and not args.no_indic:
        try:
            from indic_asr import IndicASR

            t0 = time.perf_counter()
            asr = IndicASR(threads=8).load()
            print(f"IndicConformer loaded in {time.perf_counter() - t0:.1f}s", flush=True)
            for item in manifest:
                lang = item["language"]
                if lang not in indic_langs:
                    continue
                audio = load_audio_file(ROOT / item["path"])
                hyp = asr.transcribe(audio, lang)
                c, cn = cer_pair(item["reference"], hyp, lang)
                scores[lang].setdefault("indicconformer_600m", []).append((c, cn))
        except Exception as exc:  # noqa: BLE001
            print(f"IndicConformer unavailable: {type(exc).__name__}: {exc}", flush=True)

    section: dict = {
        "measured_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "method": "synthesise the bench_tts.py round-trip sentences, transcribe, CER vs input text "
                  "(normalised; see tts_roundtrip_asr.py docstring)",
        "asr": {"whisper_large_v3": f"faster-whisper large-v3 ({args.device}), language forced, beam 5",
                "indicconformer_600m": "AI4Bharat IndicConformer-600M CTC ONNX (CPU), language forced"},
        "per_language": {},
    }
    for lang, by_asr in scores.items():
        row = {}
        for name, pairs in by_asr.items():
            row[name] = {
                "n": len(pairs),
                "cer_mean": round(statistics.mean(p[0] for p in pairs), 4),
                "cer_nospace_mean": round(statistics.mean(p[1] for p in pairs), 4),
                "cer_per_utterance": [round(p[0], 4) for p in pairs],
            }
        section["per_language"][lang] = row
        print(lang, json.dumps({k: (v["cer_mean"], v["cer_nospace_mean"]) for k, v in row.items()}), flush=True)
    results = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    results[f"roundtrip_asr{tag}"] = section
    RESULTS.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", RESULTS, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
