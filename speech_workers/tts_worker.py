"""SehatSaathi local text-to-speech worker (FastAPI, 127.0.0.1:8791 only).

Engines (all run locally, weights under ``data/models``):

* ``hi`` ``kn`` ``ta`` ``te`` - AI4Bharat Indic-TTS v1 FastPitch + HiFi-GAN v1 (MIT),
  female speaker, 22050 Hz. Character models: ``tts_text.prepare_indic`` turns digits,
  English loanwords, romanised Hindi and markdown into the model's own script and drops
  anything still outside the model vocabulary.
* ``en`` - Kokoro-82M (Apache-2.0), voice ``af_heart`` by default, 24000 Hz.
  ``SEHAT_TTS_EN_ENGINE=indic`` switches English to the Indic-TTS Indian-English voice
  (only if ``data/models/indic-tts/en`` exists). There is no silent fallback: a language
  whose engine failed to load answers 503 and is listed under ``failed`` in /health.

API
  GET  /health      -> {"ready", "loading", "languages", "engines", "voices", "sample_rates", "vocoders",
                        "failed", "device", "threads", "rss_mb", "private_mb", "load_seconds"}
  POST /synthesize  JSON {"text": str, "language": "en|hi|kn|ta|te", "speed": 0.5..2.0 | null}
                    422 bodies list only field locations and reasons, never the submitted values.
                    -> audio/wav (16-bit PCM mono). Headers: X-TTS-Engine, X-TTS-Voice,
                       X-TTS-Sample-Rate, X-TTS-Duration, X-TTS-Synth-Ms, X-TTS-Sentences.

Models load once in a background thread at startup (``ready`` stays false until every
configured language is loaded and warmed up). Inference is serialised by one lock and runs
on CPU (``torch.set_num_threads``) unless ``SEHAT_TTS_DEVICE=cuda`` is set explicitly.

Privacy: request text is never logged, stored or echoed. Coqui's tokenizer logs the whole
input when it meets an unknown character, so its logger is silenced and the text is
filtered to the model vocabulary first. Kokoro/misaki loguru output is disabled.

Environment
  SEHAT_TTS_PORT (8791)  SEHAT_TTS_LANGS (en,hi,kn,ta,te)  SEHAT_TTS_THREADS (8)
  SEHAT_TTS_DEVICE (cpu)  SEHAT_TTS_EN_ENGINE (kokoro|indic)  SEHAT_TTS_EN_VOICE (af_heart)
  SEHAT_TTS_MODELS (data/models/indic-tts)  SEHAT_TTS_MAX_CHARS (4000)

CLI
  python speech_workers/tts_worker.py                      # serve on 127.0.0.1:8791
  python speech_workers/tts_worker.py --measure-load kn    # load one engine, print JSON timings
"""

from __future__ import annotations

import os
import sys

# Must be set before torch / transformers / coqui are imported.
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("TRANSFORMERS_NO_TF", "1")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("COQUI_TOS_AGREED", "0")
# numpy/scipy OpenBLAS pre-commits a buffer per core (~2.3 GB private memory for the
# imports alone on 24 threads). Torch does the heavy maths, so two BLAS threads suffice.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

import io  # noqa: E402
import json  # noqa: E402
import logging  # noqa: E402
import re  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import wave  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from tts_text import _en_words, prepare_english, prepare_indic  # noqa: E402

HOST = "127.0.0.1"  # never bind publicly; the AI server proxies requests
PORT = int(os.environ.get("SEHAT_TTS_PORT", "8791"))
LANGS = [x.strip() for x in os.environ.get("SEHAT_TTS_LANGS", "en,hi,kn,ta,te").split(",") if x.strip()]
THREADS = int(os.environ.get("SEHAT_TTS_THREADS", "8"))
DEVICE = os.environ.get("SEHAT_TTS_DEVICE", "cpu").strip().lower()
EN_ENGINE = os.environ.get("SEHAT_TTS_EN_ENGINE", "kokoro").strip().lower()
EN_VOICE = os.environ.get("SEHAT_TTS_EN_VOICE", "af_heart").strip()
MODELS = Path(os.environ.get("SEHAT_TTS_MODELS", str(ROOT / "data" / "models" / "indic-tts")))
MAX_CHARS = int(os.environ.get("SEHAT_TTS_MAX_CHARS", "4000"))
VOCODER = os.environ.get("SEHAT_TTS_VOCODER", "onnx").strip().lower()  # onnx (if exported) | torch
SENTENCE_GAP_S = 0.22
PEAK = 0.89  # about -1 dBFS

log = logging.getLogger("sehat.tts")

LANG_ALIASES = {
    "english": "en", "hindi": "hi", "hinglish": "hi", "hi-latn": "hi", "hi_latn": "hi",
    "kannada": "kn", "tamil": "ta", "telugu": "te",
}

# Synthetic warm-up sentences (written for this worker; not user data).
WARMUP = {
    "en": "Hello, I am Sehat Saathi.",
    "hi": "नमस्ते, मैं सेहत साथी हूँ।",
    "kn": "ನಮಸ್ಕಾರ, ನಾನು ಸೆಹತ್ ಸಾಥಿ.",
    "ta": "வணக்கம், நான் சேஹத் சாத்தி.",
    "te": "నమస్కారం, నేను సెహత్ సాథీ.",
}


def _quiet_libraries() -> None:
    for name in ("TTS", "trainer", "numba", "matplotlib", "urllib3", "huggingface_hub", "phonemizer"):
        logging.getLogger(name).setLevel(logging.ERROR)
    warnings.filterwarnings("ignore")
    try:
        from loguru import logger as _loguru

        _loguru.disable("kokoro")
        _loguru.disable("misaki")
    except Exception:  # noqa: BLE001 - loguru is optional
        pass


def normalise_language(value: str) -> str:
    v = (value or "").strip().lower()
    v = LANG_ALIASES.get(v, v)
    return LANG_ALIASES.get(v.replace("_", "-").split("-")[0], v.replace("_", "-").split("-")[0])


# ---------------------------------------------------------------------------
# Engines
# ---------------------------------------------------------------------------


class IndicTTSEngine:
    """AI4Bharat Indic-TTS FastPitch + HiFi-GAN for one language."""

    family = "ai4bharat-indic-tts-v1"

    def __init__(self, lang: str, models_root: Path, device: str) -> None:
        import torch
        from TTS.utils.synthesizer import Synthesizer

        self.lang = lang
        self.device = device
        d = models_root / lang
        fp = d / "fastpitch" / "model_slim.pth"
        voc = d / "hifigan" / "generator_slim.pth"
        if not fp.exists():
            fp = d / "fastpitch" / "best_model.pth"
        if not voc.exists():
            voc = d / "hifigan" / "best_model.pth"
        for path in (fp, voc, d / "fastpitch" / "config.json", d / "hifigan" / "config.json"):
            if not path.exists():
                raise FileNotFoundError(f"missing {path.relative_to(models_root)}")
        self.syn = Synthesizer(
            tts_checkpoint=str(fp),
            tts_config_path=str(d / "fastpitch" / "config.json"),
            vocoder_checkpoint=str(voc),
            vocoder_config=str(d / "hifigan" / "config.json"),
            use_cuda=device == "cuda",
        )
        self.model = self.syn.tts_model
        self.vocoder = self.syn.vocoder_model
        self.model.eval()
        self.vocoder.eval()
        self._torch = torch
        # HiFi-GAN through onnxruntime when an export exists (export_hifigan_onnx.py):
        # same output (max abs diff ~1e-5), ~25-30% faster on this CPU.
        self.ort = None
        self.ort_pad = 0
        onnx_path = d / "hifigan" / "generator.onnx"
        if device == "cpu" and VOCODER != "torch" and onnx_path.exists():
            import onnxruntime as ort

            so = ort.SessionOptions()
            so.intra_op_num_threads = THREADS
            so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            # The CPU arena keeps the largest activation set per session (+0.7 GB after a few
            # long sentences across languages); without it memory stays flat at equal speed.
            so.enable_cpu_mem_arena = False
            self.ort = ort.InferenceSession(str(onnx_path), so, providers=["CPUExecutionProvider"])
            meta = d / "hifigan" / "generator.onnx.json"
            self.ort_pad = int(json.loads(meta.read_text(encoding="utf-8")).get("inference_padding", 0)) if meta.exists() else 0
            self.vocoder = None
            self.syn.vocoder_model = None  # free the PyTorch copy
        chars = self.syn.tts_config.characters
        self.vocab = set(getattr(chars, "characters", "") or "") | set(getattr(chars, "punctuations", "") or "")
        speakers = dict(self.model.speaker_manager.name_to_id) if self.model.speaker_manager else {}
        self.voice = "female" if "female" in speakers else (sorted(speakers)[0] if speakers else "")
        self.sample_rate = int(self.syn.output_sample_rate)
        self.base_length_scale = float(self.model.length_scale)
        audio_cfg = self.syn.tts_config.audio
        self.trim = bool("do_trim_silence" in audio_cfg and audio_cfg["do_trim_silence"])
        self.name = f"{self.family}/{lang}-fastpitch-hifigan"
        self.vocoder_backend = "onnxruntime" if self.ort is not None else "torch"

    def sentences(self, text: str) -> list[str]:
        if self.lang == "en":
            out = []
            for sent in prepare_english(text):
                sent = re.sub(r"\d[\d,]*", lambda m: f" {_en_words(int(m.group(0).replace(',', '')))} ", sent)
                kept = "".join(ch for ch in sent.lower() if ch in self.vocab or ch == " ")
                kept = re.sub(r"\s+", " ", kept).strip()
                if kept.strip(" ,.;:!?-"):
                    out.append(kept)
            return out
        return prepare_indic(text, self.lang, self.vocab)

    def synthesize_sentence(self, sentence: str, speed: float) -> np.ndarray:
        torch = self._torch
        self.model.length_scale = self.base_length_scale / speed
        try:
            with torch.inference_mode():
                out = self.model.synthesize(text=sentence, speaker=self.voice or None, use_griffin_lim=False)
                mel = out["outputs"]["model_outputs"][0].detach().cpu().numpy()
                mel = self.model.ap.denormalize(mel.T).T
                vin = np.asarray(self.syn.vocoder_ap.normalize(mel.T), dtype=np.float32)[None]  # [1, C, T]
                if self.ort is not None:
                    if self.ort_pad:
                        vin = np.pad(vin, ((0, 0), (0, 0), (self.ort_pad, self.ort_pad)), mode="edge")
                    wav = self.ort.run(None, {"mel": vin})[0].squeeze()
                else:
                    wav = self.vocoder.inference(torch.from_numpy(vin).to(self.device)).detach().cpu().numpy().squeeze()
        finally:
            self.model.length_scale = self.base_length_scale
        if self.trim:
            wav = wav[: self.model.ap.find_endpoint(wav)]
        return wav.astype(np.float32)

    def synthesize(self, text: str, speed: float) -> tuple[np.ndarray, int]:
        sents = self.sentences(text)
        if not sents:
            return np.zeros(0, dtype=np.float32), 0
        gap = np.zeros(int(SENTENCE_GAP_S * self.sample_rate), dtype=np.float32)
        parts: list[np.ndarray] = []
        for i, sent in enumerate(sents):
            if i:
                parts.append(gap)
            parts.append(self.synthesize_sentence(sent, speed))
        return np.concatenate(parts), len(sents)


class KokoroEngine:
    """Kokoro-82M English (hexgrad/Kokoro-82M from the local Hugging Face cache)."""

    family = "kokoro-82m"

    def __init__(self, voice: str, device: str) -> None:
        import torch
        from kokoro import KPipeline

        self._torch = torch
        self.lang = "en"
        lang_code = voice[:1] if voice[:1] in ("a", "b") else "a"
        self.pipe = KPipeline(lang_code=lang_code, repo_id="hexgrad/Kokoro-82M", device=device)
        self.pipe.load_voice(voice)
        self.voice = voice
        self.sample_rate = 24000
        self.name = f"{self.family}/{voice}"
        self.vocoder_backend = "torch (istftnet)"

    def sentences(self, text: str) -> list[str]:
        return prepare_english(text)

    def synthesize(self, text: str, speed: float) -> tuple[np.ndarray, int]:
        sents = self.sentences(text)
        if not sents:
            return np.zeros(0, dtype=np.float32), 0
        gap = np.zeros(int(0.08 * self.sample_rate), dtype=np.float32)
        parts: list[np.ndarray] = []
        with self._torch.inference_mode():
            # Kokoro chunks long input itself (<=510 phonemes); one call keeps the prosody.
            for result in self.pipe(" ".join(sents), voice=self.voice, speed=speed, split_pattern=r"\n+"):
                if result.audio is None:
                    continue
                if parts:
                    parts.append(gap)
                parts.append(result.audio.detach().cpu().numpy().astype(np.float32))
        if not parts:
            return np.zeros(0, dtype=np.float32), 0
        return np.concatenate(parts), len(sents)


def build_engine(lang: str, device: str):
    if lang == "en" and EN_ENGINE != "indic":
        return KokoroEngine(EN_VOICE, device)
    return IndicTTSEngine(lang, MODELS, device)


# ---------------------------------------------------------------------------
# Audio helpers
# ---------------------------------------------------------------------------


def finish_audio(wav: np.ndarray, sample_rate: int) -> np.ndarray:
    wav = np.nan_to_num(wav.astype(np.float32))
    peak = float(np.max(np.abs(wav))) if wav.size else 0.0
    if peak > 1e-4:
        wav = wav * (PEAK / peak)
    fade = min(int(0.005 * sample_rate), wav.size // 2)
    if fade > 0:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        wav[:fade] *= ramp
        wav[-fade:] *= ramp[::-1]
    return wav


def wav_bytes(wav: np.ndarray, sample_rate: int) -> bytes:
    pcm = (np.clip(wav, -1.0, 1.0) * 32767.0).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


def rss_mb() -> float | None:
    """Resident set (Windows working set; can be trimmed when RAM is short)."""
    try:
        import psutil

        return round(psutil.Process().memory_info().rss / 2**20, 1)
    except Exception:  # noqa: BLE001
        return None


def private_mb() -> float | None:
    """Private committed memory (Windows) / USS elsewhere: stable under memory pressure."""
    try:
        import psutil

        info = psutil.Process().memory_info()
        value = getattr(info, "private", None)
        if value is None:
            value = psutil.Process().memory_full_info().uss
        return round(value / 2**20, 1)
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------------------
# Worker state
# ---------------------------------------------------------------------------


class Worker:
    def __init__(self) -> None:
        self.engines: dict[str, object] = {}
        self.failed: dict[str, str] = {}
        self.load_seconds: dict[str, float] = {}
        self.loading = False
        self.done = False
        self.lock = threading.Lock()
        self.device = DEVICE

    def load_all(self) -> None:
        self.loading = True
        try:
            import torch

            torch.set_num_threads(THREADS)
            if self.device == "cuda" and not torch.cuda.is_available():
                raise RuntimeError("SEHAT_TTS_DEVICE=cuda but CUDA is not available")
            for lang in LANGS:
                t0 = time.perf_counter()
                try:
                    engine = build_engine(lang, self.device)
                    with self.lock:
                        engine.synthesize(WARMUP.get(lang, WARMUP["en"]), 1.0)
                    self.engines[lang] = engine
                    self.load_seconds[lang] = round(time.perf_counter() - t0, 2)
                    log.info("loaded %s (%s) in %.1fs, rss %s MB", lang, engine.name, self.load_seconds[lang], rss_mb())
                except Exception as exc:  # noqa: BLE001 - report per language, keep the others
                    self.failed[lang] = f"{type(exc).__name__}: {str(exc)[:200]}"
                    log.error("could not load %s: %s", lang, self.failed[lang])
        except Exception as exc:  # noqa: BLE001
            for lang in LANGS:
                self.failed.setdefault(lang, f"{type(exc).__name__}: {str(exc)[:200]}")
            log.error("worker start failed: %s", exc)
        finally:
            self.loading = False
            self.done = True

    @property
    def ready(self) -> bool:
        return self.done and bool(self.engines) and not self.failed

    def health(self) -> dict:
        return {
            "ready": self.ready,
            "loading": self.loading,
            "languages": [lang for lang in LANGS if lang in self.engines],
            "engines": {lang: e.name for lang, e in self.engines.items()},
            "voices": {lang: e.voice for lang, e in self.engines.items()},
            "sample_rates": {lang: e.sample_rate for lang, e in self.engines.items()},
            "vocoders": {lang: e.vocoder_backend for lang, e in self.engines.items()},
            "failed": dict(self.failed),
            "device": self.device,
            "threads": THREADS,
            "rss_mb": rss_mb(),
            "private_mb": private_mb(),
            "load_seconds": dict(self.load_seconds),
        }

    def synthesize(self, text: str, lang: str, speed: float) -> tuple[bytes, dict]:
        engine = self.engines[lang]
        t0 = time.perf_counter()
        with self.lock:
            wav, n_sent = engine.synthesize(text, speed)
        if wav.size == 0:
            raise ValueError("no speakable text")
        wav = finish_audio(wav, engine.sample_rate)
        ms = (time.perf_counter() - t0) * 1000
        dur = wav.size / engine.sample_rate
        meta = {
            "X-TTS-Engine": engine.name,
            "X-TTS-Voice": engine.voice,
            "X-TTS-Language": lang,
            "X-TTS-Sample-Rate": str(engine.sample_rate),
            "X-TTS-Duration": f"{dur:.3f}",
            "X-TTS-Synth-Ms": f"{ms:.0f}",
            "X-TTS-Sentences": str(n_sent),
        }
        log.info("synth lang=%s chars=%d sentences=%d audio=%.2fs time=%.0fms rtf=%.3f",
                 lang, len(text), n_sent, dur, ms, ms / 1000 / max(dur, 1e-6))
        return wav_bytes(wav, engine.sample_rate), meta


# ---------------------------------------------------------------------------
# HTTP app
# ---------------------------------------------------------------------------


from pydantic import BaseModel, Field  # noqa: E402


class SynthRequest(BaseModel):
    # Module level on purpose: with postponed annotations FastAPI cannot resolve a model
    # defined inside create_app() and would treat the body as a query parameter.
    text: str = Field(..., description="Text to speak (never logged)")
    language: str = Field("en", description="en | hi | kn | ta | te (aliases: hinglish, hi-IN, ...)")
    speed: float | None = Field(1.0, description="0.5 .. 2.0 (null or 0 means 1.0)")


def create_app(worker: Worker):
    from contextlib import asynccontextmanager

    from fastapi import FastAPI
    from fastapi.responses import JSONResponse, Response

    @asynccontextmanager
    async def lifespan(_app):
        threading.Thread(target=worker.load_all, name="tts-loader", daemon=True).start()
        yield

    app = FastAPI(title="SehatSaathi TTS worker", version="1.0", lifespan=lifespan)

    from fastapi.exceptions import RequestValidationError

    @app.exception_handler(RequestValidationError)
    async def _invalid_body(_request, exc: RequestValidationError):
        # FastAPI's default 422 body echoes the submitted values ("input"), which can be the
        # user's reply text. Return only where and why the body is wrong.
        errors = [{"loc": list(e.get("loc", ())), "msg": e.get("msg", ""), "type": e.get("type", "")}
                  for e in exc.errors()]
        return JSONResponse({"detail": "invalid request body", "errors": errors}, status_code=422)

    @app.get("/health")
    def health():
        return worker.health()

    @app.post("/synthesize")
    def synthesize(req: SynthRequest):
        lang = normalise_language(req.language)
        if lang not in LANGS and lang not in worker.engines:
            return JSONResponse({"detail": f"unsupported language '{lang}'", "supported": LANGS}, status_code=400)
        if lang not in worker.engines:
            if not worker.done:
                return JSONResponse({"detail": "models are still loading"}, status_code=503,
                                    headers={"Retry-After": "5"})
            return JSONResponse({"detail": f"{lang} voice unavailable", "reason": worker.failed.get(lang, "not loaded")},
                                status_code=503)
        text = req.text or ""
        if not text.strip():
            return JSONResponse({"detail": "empty text"}, status_code=422)
        if len(text) > MAX_CHARS:
            return JSONResponse({"detail": f"text longer than {MAX_CHARS} characters"}, status_code=413)
        speed = min(2.0, max(0.5, float(req.speed or 1.0)))
        try:
            audio, meta = worker.synthesize(text, lang, speed)
        except ValueError as exc:
            return JSONResponse({"detail": str(exc)}, status_code=422)
        except Exception as exc:  # noqa: BLE001 - never include the text in the error
            log.error("synthesis failed lang=%s: %s", lang, type(exc).__name__)
            return JSONResponse({"detail": "synthesis failed", "error": type(exc).__name__}, status_code=500)
        return Response(content=audio, media_type="audio/wav", headers=meta)

    return app


def _measure_load(lang: str) -> None:
    """Load one engine in this process and print JSON load/warm-up timings and RSS."""
    t_imp = time.perf_counter()
    import torch

    torch.set_num_threads(THREADS)
    if lang == "en" and EN_ENGINE != "indic":
        import kokoro  # noqa: F401
    else:
        import TTS.utils.synthesizer  # noqa: F401
    import_s = time.perf_counter() - t_imp
    base = rss_mb()
    base_private = private_mb()
    t0 = time.perf_counter()
    engine = build_engine(lang, DEVICE)
    load_s = time.perf_counter() - t0
    after_load = rss_mb()
    t1 = time.perf_counter()
    engine.synthesize(WARMUP[lang], 1.0)
    warm_s = time.perf_counter() - t1
    print(json.dumps({
        "language": lang, "engine": engine.name, "voice": engine.voice, "sample_rate": engine.sample_rate,
        "import_s": round(import_s, 2), "import_rss_mb": base, "load_s": round(load_s, 2),
        "warmup_s": round(warm_s, 2),
        "rss_after_load_mb": after_load, "rss_after_warmup_mb": rss_mb(),
        "private_before_load_mb": base_private, "private_after_warmup_mb": private_mb(),
    }))


def main() -> None:
    _quiet_libraries()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if len(sys.argv) >= 3 and sys.argv[1] == "--measure-load":
        logging.getLogger("sehat.tts").setLevel(logging.WARNING)
        _measure_load(normalise_language(sys.argv[2]))
        return
    import uvicorn

    worker = Worker()
    uvicorn.run(create_app(worker), host=HOST, port=PORT, log_level="info", access_log=True)


if __name__ == "__main__":
    main()
