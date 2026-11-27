"""Speech recognition: ffmpeg decoding + a pluggable engine (faster-whisper by default).

Audio is decoded through stdin/stdout pipes. Containers that need seeking
(MP4/M4A/3GP from Android recorders) go through a private temporary file that is
deleted in a finally block, so no personal audio is left on disk.
"""

from __future__ import annotations

import importlib.util
import logging
import os
import shutil
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import numpy as np

log = logging.getLogger("sehat.asr")

SAMPLE_RATE = 16000
SEEKABLE_ONLY = ("mp4", "m4a", "3gp", "3gpp", "quicktime", "aac", "x-m4a")

# Short native-script prompts nudge Whisper towards the right script (e.g. Devanagari, not Urdu).
INITIAL_PROMPTS = {
    "en": "A question about health or a government health scheme.",
    "hi": "नमस्ते, मुझे सेहत के बारे में पूछना है।",
    "kn": "ನಮಸ್ಕಾರ, ನನಗೆ ಆರೋಗ್ಯದ ಬಗ್ಗೆ ಕೇಳಬೇಕು.",
    "ta": "வணக்கம், எனக்கு உடல்நலம் பற்றி கேட்க வேண்டும்.",
    "te": "నమస్కారం, నాకు ఆరోగ్యం గురించి అడగాలి.",
}
HALLUCINATIONS = {
    "thank you", "thank you.", "thanks for watching", "thanks for watching!", "thank you for watching",
    "subscribe", "you", "bye", "bye.", "धन्यवाद", "धन्यवाद।", "शुक्रिया", "ధన్యవాదాలు", "நன்றி", "ಧನ್ಯವಾದಗಳು",
}


class AudioDecodeError(RuntimeError):
    pass


class AudioTooLong(AudioDecodeError):
    pass


class ASRError(RuntimeError):
    pass


@dataclass
class ASRResult:
    text: str
    language: str
    no_speech: bool
    duration_s: float
    timing_ms: dict[str, int] = field(default_factory=dict)
    # spoken-language identification (restricted to the supported languages), when it ran
    language_probs: dict[str, float] | None = None
    language_reason: str = ""


class ASREngine(Protocol):
    name: str
    model_name: str

    @property
    def ready(self) -> bool: ...

    def transcribe(self, audio: bytes, mime: str | None, language: str) -> ASRResult: ...


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def decode_audio(audio: bytes, mime: str | None = None, timeout_s: float = 30.0) -> np.ndarray:
    """Decode any container/codec to 16 kHz mono float32 using ffmpeg."""
    if not audio:
        raise AudioDecodeError("empty audio")
    if not ffmpeg_available():
        raise AudioDecodeError("ffmpeg is not installed or not on PATH")
    base_cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin"]
    out_args = ["-vn", "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "f32le", "pipe:1"]
    mime_l = (mime or "").lower()
    needs_file = any(tag in mime_l for tag in SEEKABLE_ONLY)
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    def run(cmd: list[str], data: bytes | None) -> bytes:
        proc = subprocess.run(  # noqa: S603 - fixed argument list, no shell
            cmd, input=data, capture_output=True, timeout=timeout_s, creationflags=creationflags
        )
        if proc.returncode != 0 or not proc.stdout:
            raise AudioDecodeError("ffmpeg could not decode the audio")
        return proc.stdout

    raw: bytes | None = None
    if not needs_file:
        try:
            raw = run(base_cmd + ["-i", "pipe:0"] + out_args, audio)
        except (AudioDecodeError, subprocess.TimeoutExpired):
            raw = None
    if raw is None:
        fd, path = tempfile.mkstemp(prefix="sehat-asr-", suffix=".bin")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(audio)
            raw = run(base_cmd + ["-i", path] + out_args, None)
        except subprocess.TimeoutExpired as exc:
            raise AudioDecodeError("ffmpeg timed out") from exc
        finally:
            try:
                os.remove(path)
            except OSError:
                pass
    samples = np.frombuffer(raw, dtype=np.float32).copy()
    if samples.size == 0:
        raise AudioDecodeError("no audio samples")
    return samples


class FasterWhisperEngine:
    name = "faster-whisper"

    def __init__(
        self,
        model_name: str = "large-v3",
        device: str = "cuda",
        compute_type: str = "int8_float16",
        beam_size: int = 5,
        max_seconds: float = 60.0,
        busy_timeout_s: float = 40.0,
        rescue_model: str | None = "medium",
        gpu_deadline_s: float = 12.0,
    ) -> None:
        self.model_name = model_name
        self.busy_timeout_s = busy_timeout_s
        self.rescue_model = rescue_model or None
        self.gpu_deadline_s = gpu_deadline_s
        self._rescue = None
        self._rescue_lock = threading.Lock()
        self._rescue_run_lock = threading.Lock()
        self.rescues = 0
        self.device = device
        self.compute_type = compute_type
        self.beam_size = beam_size
        self.max_seconds = max_seconds
        self._model = None
        self._lock = threading.Lock()
        self._gpu_due: float | None = None  # when the running GPU job should have finished
        self.active_device: str | None = None
        self.load_ms: float | None = None
        self.failed: str | None = None

    @property
    def ready(self) -> bool:
        return self._model is not None

    def describe(self) -> dict:
        info = {"engine": self.name, "model": self.model_name, "ready": self.ready, "device": self.active_device,
                "failed": self.failed}
        if self.rescue_model and self.device == "cuda":
            info["cpu_rescue"] = {"model": self.rescue_model, "ready": self._rescue is not None, "used": self.rescues}
        return info

    def _load(self, device: str, compute_type: str):
        from faster_whisper import WhisperModel

        start = time.perf_counter()
        try:  # cached copy first, so a demo without internet does not stall on a hub check
            model = WhisperModel(self.model_name, device=device, compute_type=compute_type, local_files_only=True)
        except Exception as exc:  # noqa: BLE001
            if device == "cuda" and "out of memory" in str(exc).lower():
                raise
            model = WhisperModel(self.model_name, device=device, compute_type=compute_type)
        self.load_ms = (time.perf_counter() - start) * 1000
        self.active_device = device
        log.info("ASR %s loaded on %s (%s) in %.0f ms", self.model_name, device, compute_type, self.load_ms)
        return model

    def _ensure(self):
        if self._model is not None:
            return self._model
        if self.device == "cuda":
            try:
                self._model = self._load("cuda", self.compute_type)
                return self._model
            except Exception as exc:  # noqa: BLE001 - CUDA OOM, missing cuDNN, etc.
                log.warning("ASR on CUDA failed (%s); falling back to CPU int8", type(exc).__name__)
        try:
            self._model = self._load("cpu", "int8")
            self.failed = None
        except Exception as exc:  # noqa: BLE001
            self.failed = type(exc).__name__
            raise ASRError("speech model could not be loaded") from exc
        return self._model

    def warmup(self) -> None:
        with self._lock:
            model = self._ensure()
            # a short synthetic tone through the real decoding path (VAD + beam search) so the
            # first user request does not pay for kernel set-up
            t = np.arange(int(1.5 * SAMPLE_RATE), dtype=np.float32) / SAMPLE_RATE
            tone = (0.1 * np.sin(2 * np.pi * 220 * t) * (1 + np.sin(2 * np.pi * 3 * t))).astype(np.float32)
            for audio, vad in ((np.zeros(SAMPLE_RATE // 2, dtype=np.float32), False), (tone, True)):
                try:
                    segments, _ = model.transcribe(audio, language="hi", beam_size=self.beam_size, vad_filter=vad,
                                                   condition_on_previous_text=False)
                    list(segments)
                except Exception:  # noqa: BLE001
                    pass

    def _run(self, model, samples: np.ndarray, language: str):
        segments, info = model.transcribe(
            samples,
            language=language,
            task="transcribe",
            beam_size=self.beam_size,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
            condition_on_previous_text=False,
            initial_prompt=INITIAL_PROMPTS.get(language),
            temperature=[0.0, 0.2, 0.4],
            no_speech_threshold=0.6,
        )
        texts = []
        for seg in segments:
            if getattr(seg, "no_speech_prob", 0.0) > 0.7 and getattr(seg, "avg_logprob", 0.0) < -1.0:
                continue
            texts.append(seg.text.strip())
        return " ".join(t for t in texts if t).strip(), info

    def _gpu_transcribe(self, samples: np.ndarray, language: str, wait_s: float) -> str:
        """Run on the main model; raises ASRError if the engine stays busy for wait_s."""
        if not self._lock.acquire(timeout=wait_s):
            raise ASRError("speech engine is busy")
        self._gpu_due = time.perf_counter() + wait_s
        try:
            model = self._ensure()
            try:
                text, _info = self._run(model, samples, language)
            except RuntimeError as exc:
                if self.active_device == "cuda" and ("out of memory" in str(exc).lower() or "cuda" in str(exc).lower()):
                    log.warning("ASR CUDA error during decoding; reloading on CPU")
                    self._model = None
                    self.device = "cpu"
                    model = self._ensure()
                    text, _info = self._run(model, samples, language)
                else:
                    raise ASRError("speech recognition failed") from exc
        finally:
            self._gpu_due = None
            self._lock.release()
        return text

    def detect_language(self, samples: np.ndarray, candidates=("en", "hi", "kn", "ta", "te"),
                        wait_s: float = 3.0) -> dict[str, float] | None:
        """Whisper language-ID probabilities over `candidates` (renormalised); None if busy or failed.

        Uses only the first 30 s and a single encoder pass, so it costs a fraction of a transcription.
        """
        if not self._lock.acquire(timeout=wait_s):
            return None
        try:
            model = self._ensure()
            _lang, _prob, all_probs = model.detect_language(samples[: 30 * SAMPLE_RATE], vad_filter=True)
        except Exception as exc:  # noqa: BLE001 - never let language-ID break a voice turn
            log.warning("spoken language detection failed: %s", type(exc).__name__)
            return None
        finally:
            self._lock.release()
        subset = {code: float(p) for code, p in all_probs if code in candidates}
        total = sum(subset.values())
        if total <= 0:
            return None
        return {code: round(p / total, 4) for code, p in subset.items()}

    def spot_wake(self, samples: np.ndarray, wait_s: float = 5.0) -> float | None:
        """Keyword spotting for "SeSha": end time (s) of the wake word, or None.

        Whisper is primed with the name (prompt + hotword) and run on the first 3.5 s only, with
        word timestamps, so a made-up name that the normal transcript spells unpredictably is
        recognised reliably and the question audio after it can be cut out exactly.
        """
        from .wake import spot_primed_words

        clip = samples[: int(3.5 * SAMPLE_RATE)]
        if clip.size < int(0.25 * SAMPLE_RATE) or not self._lock.acquire(timeout=wait_s):
            return None
        try:
            model = self._ensure()
            segments, _info = model.transcribe(
                clip, language="en", task="transcribe", beam_size=3, vad_filter=False, word_timestamps=True,
                condition_on_previous_text=False, temperature=0.0,
                initial_prompt="Sesha. Hey Sesha.", hotwords="Sesha",
            )
            raw = [(w.word, float(w.start), float(w.end), float(getattr(w, "probability", 1.0)))
                   for seg in segments for w in (seg.words or [])][:8]
        except Exception as exc:  # noqa: BLE001 - never let wake spotting break a voice turn
            log.warning("wake spotting failed: %s", type(exc).__name__)
            return None
        finally:
            self._lock.release()
        return spot_primed_words(raw)

    # (wake-word spotting helpers live in wake.py: spot_primed_words)

    def gpu_stuck(self) -> bool:
        """True while an earlier GPU job is still running past its own deadline."""
        due = self._gpu_due
        return due is not None and time.perf_counter() > due

    # ---- CPU rescue model: used only when the GPU model misses its deadline (GPU saturated)
    def _get_rescue(self):
        if self._rescue is None:
            with self._rescue_lock:
                if self._rescue is None:
                    from faster_whisper import WhisperModel

                    start = time.perf_counter()
                    try:
                        self._rescue = WhisperModel(self.rescue_model, device="cpu", compute_type="int8",
                                                    local_files_only=True)
                    except Exception:  # noqa: BLE001
                        self._rescue = WhisperModel(self.rescue_model, device="cpu", compute_type="int8")
                    log.info("ASR rescue model %s loaded on cpu in %.0f ms", self.rescue_model,
                             (time.perf_counter() - start) * 1000)
        return self._rescue

    def warmup_rescue(self) -> None:
        if self.rescue_model and self.device == "cuda":
            self._get_rescue()

    def _rescue_transcribe(self, samples: np.ndarray, language: str) -> str:
        model = self._get_rescue()
        with self._rescue_run_lock:
            text, _info = self._run(model, samples, language)
        self.rescues += 1
        return text

    def transcribe(self, audio: bytes, mime: str | None, language: str) -> ASRResult:
        timing: dict[str, int] = {}
        t0 = time.perf_counter()
        samples = decode_audio(audio, mime)
        timing["decode"] = int((time.perf_counter() - t0) * 1000)
        duration = samples.size / SAMPLE_RATE
        if duration > self.max_seconds + 1:
            raise AudioTooLong(f"audio is longer than {int(self.max_seconds)} seconds")
        if duration < 0.25 or float(np.abs(samples).max(initial=0.0)) < 1e-4:
            return ASRResult("", language, True, round(duration, 2), timing)
        t1 = time.perf_counter()
        use_rescue = bool(self.rescue_model) and self.device == "cuda"
        if not use_rescue:
            text = self._gpu_transcribe(samples, language, self.busy_timeout_s)
        else:
            # GPU call in a helper thread with a deadline: a stuck or very slow GPU (another program
            # using it) falls back to the CPU model instead of leaving the user waiting.
            deadline = max(self.gpu_deadline_s, 2.5 * duration)
            box: dict = {}
            finished = threading.Event()

            def work() -> None:
                try:
                    box["text"] = self._gpu_transcribe(samples, language, deadline)
                except Exception as exc:  # noqa: BLE001
                    box["error"] = exc
                finally:
                    finished.set()

            # an earlier recording is still stuck on the GPU: go straight to the CPU model
            # instead of making this user wait for the full deadline again
            stuck = self.gpu_stuck()
            if not stuck:
                threading.Thread(target=work, name="sehat-asr-gpu", daemon=True).start()
            if not stuck and finished.wait(deadline) and "text" in box:
                text = box["text"]
            else:
                error = box.get("error")
                if isinstance(error, ASRError) and "busy" not in str(error):
                    raise error
                log.warning("GPU speech recognition missed its %.0f s deadline; using the CPU %s model",
                            deadline, self.rescue_model)
                timing["gpu_wait"] = int((time.perf_counter() - t1) * 1000)
                t2 = time.perf_counter()
                try:
                    text = self._rescue_transcribe(samples, language)
                except Exception as exc:  # noqa: BLE001
                    raise ASRError("speech recognition failed") from exc
                timing["rescue"] = int((time.perf_counter() - t2) * 1000)
        timing["asr"] = int((time.perf_counter() - t1) * 1000) - timing.get("gpu_wait", 0) - timing.get("rescue", 0)
        if text.lower().strip() in HALLUCINATIONS and duration < 3.0:
            text = ""
        return ASRResult(text, language, not bool(text), round(duration, 2), timing)


# ---------------------------------------------------------------- AI4Bharat IndicConformer (optional)

INDIC_MODULE = Path(__file__).resolve().parent.parent / "speech_workers" / "indic_asr.py"


def _load_indic_module():
    """Import speech_workers/indic_asr.py by path (that folder is not a package)."""
    import sys

    name = "sehat_indic_asr"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, INDIC_MODULE)
    if spec is None or spec.loader is None:
        raise ImportError("speech_workers/indic_asr.py not found")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses need the module registered while it executes
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(name, None)
        raise
    return module


class IndicConformerEngine:
    """CPU ONNX IndicConformer-600M recogniser (speech_workers/indic_asr.py) behind the ASREngine API."""

    name = "indic-conformer"
    model_name = "IndicConformer-600M"

    def __init__(self, recognizer=None, max_seconds: float = 60.0) -> None:
        self._recognizer = recognizer
        self.max_seconds = max_seconds
        self.failed: str | None = None
        self._lock = threading.Lock()

    @classmethod
    def available(cls) -> bool:
        """True when the worker module and every model file are present (no model is loaded)."""
        try:
            module = _load_indic_module()
            return not module.IndicASR().missing_files()
        except Exception:  # noqa: BLE001
            return False

    def _get(self):
        if self._recognizer is None:
            with self._lock:
                if self._recognizer is None:
                    self._recognizer = _load_indic_module().IndicASR()
        return self._recognizer

    @property
    def ready(self) -> bool:
        return bool(self._recognizer is not None and getattr(self._recognizer, "loaded", False))

    def describe(self) -> dict:
        return {"engine": self.name, "model": self.model_name, "ready": self.ready, "device": "cpu",
                "failed": self.failed}

    def warmup(self) -> None:
        try:
            recognizer = self._get().load()
            self.failed = None
        except Exception as exc:  # noqa: BLE001
            self.failed = type(exc).__name__
            raise
        # one forward pass on a synthetic tone so ONNX Runtime finishes its first-run set-up now
        decode = getattr(recognizer, "_decode", None)
        if decode is not None:
            t = np.arange(SAMPLE_RATE, dtype=np.float32) / SAMPLE_RATE
            try:
                decode((0.05 * np.sin(2 * np.pi * 300 * t)).astype(np.float32), "kn")
            except Exception:  # noqa: BLE001
                pass

    def decode_candidates(self, samples: np.ndarray, languages) -> dict[str, tuple[str, float]]:
        """Decode the same audio in each language: {language: (text, CTC confidence)}.

        Whisper's language-ID mostly calls Kannada and Telugu speech "Tamil" (FLEURS: kn 2.5%,
        te 0% correct). Decoding with each Dravidian head and keeping the most confident one
        brings that to kn 95% / te 87.5% (eval/lid_eval.py).
        """
        recognizer = self._get()
        out: dict[str, tuple[str, float]] = {}
        if hasattr(recognizer, "transcribe_multi"):  # one shared encoder pass for all candidates
            try:
                results = recognizer.transcribe_multi(samples, list(languages))
                return {lang: ((res.text or "").strip(), float(res.confidence or 0.0)) for lang, res in results.items()}
            except Exception:  # noqa: BLE001 - fall back to one decode per language
                out = {}
        for lang in languages:
            try:
                res = recognizer.transcribe_detailed(samples, lang)
            except Exception:  # noqa: BLE001
                continue
            out[lang] = ((res.text or "").strip(), float(res.confidence or 0.0))
        return out

    def transcribe(self, audio: bytes, mime: str | None, language: str) -> ASRResult:
        timing: dict[str, int] = {}
        t0 = time.perf_counter()
        samples = decode_audio(audio, mime)
        timing["decode"] = int((time.perf_counter() - t0) * 1000)
        duration = samples.size / SAMPLE_RATE
        if duration > self.max_seconds + 1:
            raise AudioTooLong(f"audio is longer than {int(self.max_seconds)} seconds")
        if duration < 0.25 or float(np.abs(samples).max(initial=0.0)) < 1e-4:
            return ASRResult("", language, True, round(duration, 2), timing)
        t1 = time.perf_counter()
        try:
            result = self._get().transcribe_detailed(samples, language)
            self.failed = None
        except Exception as exc:  # noqa: BLE001
            self.failed = type(exc).__name__
            raise ASRError("Indic speech recognition failed") from exc
        timing["asr"] = int((time.perf_counter() - t1) * 1000)
        text = (result.text or "").strip()
        return ASRResult(text, language, not bool(text), round(duration, 2), timing)


def _pcm16_wav(samples: np.ndarray, rate: int = SAMPLE_RATE) -> bytes:
    import io
    import wave

    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2").tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


class ASRRouter:
    """Routes each language to an engine (e.g. Whisper for en/hi, IndicConformer for kn/ta/te)."""

    def __init__(self, default: ASREngine, routes: dict[str, ASREngine] | None = None) -> None:
        self.default = default
        self.routes = dict(routes or {})

    def engine_for(self, language: str) -> ASREngine:
        return self.routes.get(language, self.default)

    @property
    def ready(self) -> bool:
        return all(getattr(e, "ready", False) for e in self._engines())

    def _engines(self) -> list:
        seen: list = [self.default]
        for engine in self.routes.values():
            if all(engine is not e for e in seen):
                seen.append(engine)
        return seen

    def transcribe(self, audio: bytes, mime: str | None, language: str) -> ASRResult:
        return self.engine_for(language).transcribe(audio, mime, language)

    def transcribe_auto(self, audio: bytes, mime: str | None, preferred: str) -> ASRResult:
        """Identify the spoken language first, then transcribe with that language's engine.

        The selected language wins unless language-ID is confident about another supported one,
        so a person who selected English but asks in Hindi is transcribed (and answered) in Hindi.
        """
        from .langid import LANGS, choose_spoken_language

        detector = self.default if hasattr(self.default, "detect_language") else None
        if detector is None:
            return self.transcribe(audio, mime, preferred)
        t0 = time.perf_counter()
        probs = None
        duration = 0.0
        try:
            samples = decode_audio(audio, mime)
            duration = samples.size / SAMPLE_RATE
            if duration >= 1.0 and float(np.abs(samples).max(initial=0.0)) >= 1e-4:
                probs = detector.detect_language(samples, LANGS)
        except AudioDecodeError:
            raise
        except Exception as exc:  # noqa: BLE001
            log.warning("language-ID step failed: %s", type(exc).__name__)
        lid_ms = int((time.perf_counter() - t0) * 1000)
        language, reason = choose_spoken_language(preferred, probs, duration)

        # Whisper confuses the Dravidian languages with each other, so when it says "Kannada,
        # Tamil or Telugu" let IndicConformer's confidence pick which one (and reuse that text).
        dravidian = ("kn", "ta", "te")
        indic = next((self.routes.get(c) for c in dravidian if hasattr(self.routes.get(c), "decode_candidates")), None)
        if indic is not None and probs and duration >= 1.0 and max(probs, key=probs.get) in dravidian:
            t1 = time.perf_counter()
            cands = indic.decode_candidates(samples, dravidian) if duration <= 61 else {}
            if cands:
                best = max(cands, key=lambda c: cands[c][1])
                group = sum(probs.get(c, 0.0) for c in dravidian)
                if preferred in dravidian:
                    language, reason = best, "indic_confidence"
                elif group >= 0.70 and group - probs.get(preferred, 0.0) >= 0.40:
                    language, reason = best, "indic_confidence"
                else:
                    language, reason = preferred, "selected_uncertain"
                if language in cands:
                    text = cands[language][0]
                    if language != preferred:
                        log.info("spoken language %s detected (selected %s)", language, preferred)
                    timing = {"decode": 0, "lid": lid_ms, "asr": int((time.perf_counter() - t1) * 1000)}
                    return ASRResult(text, language, not bool(text), round(duration, 2), timing, probs, reason)

        if language != preferred:
            log.info("spoken language %s detected (selected %s)", language, preferred)
        result = self.transcribe(audio, mime, language)
        result.language = language
        result.language_probs = probs
        result.language_reason = reason
        result.timing_ms["lid"] = lid_ms
        return result

    def transcribe_wake(self, audio: bytes, mime: str | None, preferred: str, auto: bool = True) -> tuple[ASRResult, bool]:
        """Hands-free turn: (result, wake_found). result.text is only the question after "SeSha".

        1. Keyword spotting: Whisper primed with the name finds the wake word and where it ends.
        2. The audio after it is transcribed with the normal language-ID + routing.
        3. If spotting finds nothing, fall back to the full transcript and the text pattern match.
        """
        from .wake import split_wake

        transcribe = self.transcribe_auto if auto else self.transcribe
        samples = decode_audio(audio, mime)
        duration = samples.size / SAMPLE_RATE
        spotter = self.default if hasattr(self.default, "spot_wake") else None
        if spotter is not None and duration >= 0.3 and float(np.abs(samples).max(initial=0.0)) >= 1e-4:
            t0 = time.perf_counter()
            end_s = spotter.spot_wake(samples)
            spot_ms = int((time.perf_counter() - t0) * 1000)
            if end_s is not None:
                rest = samples[int(min(duration, end_s + 0.05) * SAMPLE_RATE):]
                if rest.size / SAMPLE_RATE >= 0.6 and float(np.abs(rest).max(initial=0.0)) >= 1e-3:
                    result = transcribe(_pcm16_wav(rest), "audio/wav", preferred)
                    found, tail = split_wake(result.text or "")  # drop a wake word repeated in the tail
                    if found:
                        result.text = tail
                    result.no_speech = not bool((result.text or "").strip())
                else:
                    result = ASRResult("", preferred, True, round(duration, 2), {})
                result.duration_s = round(duration, 2)
                result.timing_ms["wake_spot"] = spot_ms
                return result, True
        result = transcribe(audio, mime, preferred)
        found, tail = split_wake(result.text or "") if (result.text or "").strip() else (False, "")
        if found:
            result.text = tail
            result.no_speech = not bool(tail.strip())
        return result, found

    def warmup(self) -> None:
        errors = []
        for engine in self._engines():
            if hasattr(engine, "warmup"):
                try:
                    engine.warmup()
                except Exception as exc:  # noqa: BLE001
                    errors.append(type(exc).__name__)
        for engine in self._engines():
            if hasattr(engine, "warmup_rescue"):
                try:
                    engine.warmup_rescue()
                except Exception as exc:  # noqa: BLE001
                    errors.append("rescue " + type(exc).__name__)
        if errors:
            raise ASRError("warm-up failed for: " + ", ".join(errors))

    def describe(self) -> dict:
        base = self.default.describe() if hasattr(self.default, "describe") else {
            "engine": getattr(self.default, "name", "asr"), "model": getattr(self.default, "model_name", ""),
            "ready": getattr(self.default, "ready", False)}
        base = dict(base)
        base["ready"] = self.ready
        by_language = {}
        for lang in ("en", "hi", "kn", "ta", "te"):
            engine = self.engine_for(lang)
            by_language[lang] = getattr(engine, "name", "asr")
        base["languages"] = by_language
        if self.routes:
            base["engines"] = [e.describe() for e in self._engines() if hasattr(e, "describe")]
        return base


def build_asr(settings) -> ASRRouter:
    whisper = FasterWhisperEngine(
        settings.asr_model, device=settings.asr_device, compute_type=settings.asr_compute_type,
        beam_size=settings.asr_beam_size, busy_timeout_s=max(5.0, settings.asr_timeout_s - 5.0),
        rescue_model=settings.asr_rescue_model, gpu_deadline_s=settings.asr_gpu_deadline_s,
    )
    routes: dict[str, ASREngine] = {}
    langs = list(getattr(settings, "asr_indic_langs", []) or [])
    if langs:
        if IndicConformerEngine.available():
            indic = IndicConformerEngine()
            routes = {lang: indic for lang in langs}
            log.info("ASR routing: IndicConformer for %s, faster-whisper for the rest", ",".join(langs))
        else:
            log.warning("IndicConformer requested for %s but its files are missing; using faster-whisper",
                        ",".join(langs))
    return ASRRouter(whisper, routes)
