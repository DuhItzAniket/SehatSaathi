"""Text-to-speech engines behind one registry.

* "local": Meta MMS-TTS (VITS) for eng/hin/kan/tam/tel through transformers, on the PC.
  Digits are spelled out in the language and Latin-script words inside Indic text are
  spoken with the English model, because MMS vocabularies have no digits or Latin letters.
* "online": Microsoft neural voices through edge-tts (clearly labelled: the reply text
  leaves the PC). There is no silent fallback between engines.

Other engines (for example an Indic Parler-TTS or Kokoro worker process) can be added with
TTSRegistry.register().
"""

from __future__ import annotations

import asyncio
import io
import logging
import threading
import time
import wave
from typing import Any, Protocol

import numpy as np

from .text import (
    SentenceStreamer,
    clean_for_speech,
    script_runs,
    spell_numbers,
    split_sentences,
)

log = logging.getLogger("sehat.tts")

__all__ = ["SentenceStreamer", "split_sentences", "TTSRegistry", "MMSEngine", "EdgeEngine", "TTSError", "wav_bytes"]


class TTSError(RuntimeError):
    pass


class TTSEngine(Protocol):
    id: str
    label: str
    languages: list[str]

    @property
    def ready(self) -> bool: ...

    def synthesize(self, text: str, language: str) -> tuple[bytes, str]: ...


def wav_bytes(samples: np.ndarray, sample_rate: int) -> bytes:
    samples = np.clip(np.asarray(samples, dtype=np.float32), -1.0, 1.0)
    pcm = (samples * 32767.0).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm.tobytes())
    return buf.getvalue()


def read_wav(data: bytes) -> tuple[np.ndarray, int]:
    with wave.open(io.BytesIO(data), "rb") as wav:
        rate = wav.getframerate()
        frames = wav.readframes(wav.getnframes())
    return np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32767.0, rate


# ---------------------------------------------------------------- online (edge-tts)

EDGE_VOICES = {
    "en": "en-IN-NeerjaNeural",
    "hi": "hi-IN-SwaraNeural",
    "kn": "kn-IN-SapnaNeural",
    "ta": "ta-IN-PallaviNeural",
    "te": "te-IN-ShrutiNeural",
}


class EdgeEngine:
    id = "online"
    label = "Online natural voice"
    languages = ["en", "hi", "kn", "ta", "te"]

    def __init__(self, voices: dict[str, str] | None = None, rate: str = "-5%", timeout_s: float = 20.0) -> None:
        self.voices = dict(voices or EDGE_VOICES)
        self.rate = rate
        self.timeout_s = timeout_s

    @property
    def ready(self) -> bool:
        return True  # needs internet at call time

    async def asynthesize(self, text: str, language: str) -> bytes:
        import edge_tts

        voice = self.voices.get(language, self.voices["en"])
        communicate = edge_tts.Communicate(text, voice, rate=self.rate)
        chunks: list[bytes] = []
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio" and chunk.get("data"):
                chunks.append(chunk["data"])
        if not chunks:
            raise TTSError("online voice returned no audio")
        return b"".join(chunks)

    def synthesize(self, text: str, language: str) -> tuple[bytes, str]:
        text = clean_for_speech(text)
        if not text:
            raise TTSError("nothing to speak")
        try:
            audio = asyncio.run(asyncio.wait_for(self.asynthesize(text, language), self.timeout_s))
        except TTSError:
            raise
        except Exception as exc:  # noqa: BLE001 - network errors, timeouts
            raise TTSError("online voice is not reachable") from exc
        return audio, "audio/mpeg"


# ---------------------------------------------------------------- local (MMS-TTS)

MMS_MODELS = {
    "en": "facebook/mms-tts-eng",
    "hi": "facebook/mms-tts-hin",
    "kn": "facebook/mms-tts-kan",
    "ta": "facebook/mms-tts-tam",
    "te": "facebook/mms-tts-tel",
}


class MMSEngine:
    id = "local"
    label = "PC voice"
    languages = ["en", "hi", "kn", "ta", "te"]

    def __init__(self, device: str = "cpu", speaking_rate: float = 1.0, seed: int = 7) -> None:
        self.device_pref = device
        self.speaking_rate = speaking_rate
        self.seed = seed
        self._models: dict[str, tuple] = {}
        self._load_lock = threading.Lock()
        self._run_locks = {lang: threading.Lock() for lang in MMS_MODELS}
        self._uroman = None
        self.failed: dict[str, str] = {}
        self.sample_rate = 16000

    @property
    def ready(self) -> bool:
        return bool(self._models)

    def loaded_languages(self) -> list[str]:
        return sorted(self._models)

    def _device(self) -> str:
        # Keep "cpu" unless asked: torch cuDNN on the GPU next to CTranslate2 Whisper on the GPU
        # can abort the whole process (cuDNN symbol clash).
        if self.device_pref in ("cpu", "cuda"):
            return self.device_pref
        try:
            import torch

            if torch.cuda.is_available():
                free, _total = torch.cuda.mem_get_info()
                if free > 1.5 * 1024**3:
                    return "cuda"
        except Exception:  # noqa: BLE001
            pass
        return "cpu"

    def _get(self, language: str):
        if language in self._models:
            return self._models[language]
        with self._load_lock:
            if language in self._models:
                return self._models[language]
            from transformers import AutoTokenizer, VitsModel

            start = time.perf_counter()
            repo = MMS_MODELS[language]
            try:
                try:  # cached copy first: no hub round-trip when the demo runs offline
                    tokenizer = AutoTokenizer.from_pretrained(repo, local_files_only=True)
                    model = VitsModel.from_pretrained(repo, local_files_only=True)
                except Exception:  # noqa: BLE001
                    tokenizer = AutoTokenizer.from_pretrained(repo)
                    model = VitsModel.from_pretrained(repo)
                device = self._device()
                model = model.to(device).eval()
                model.speaking_rate = self.speaking_rate
            except Exception as exc:  # noqa: BLE001
                self.failed[language] = type(exc).__name__
                raise TTSError(f"local voice for {language} could not be loaded") from exc
            self.sample_rate = int(getattr(model.config, "sampling_rate", 16000))
            vocab = set(tokenizer.get_vocab())
            self._models[language] = (tokenizer, model, device, vocab)
            log.info("MMS-TTS %s loaded on %s in %.0f ms", language, device, (time.perf_counter() - start) * 1000)
            return self._models[language]

    WARM_TEXT = {"en": "hello", "hi": "नमस्ते", "kn": "ನಮಸ್ಕಾರ", "ta": "வணக்கம்", "te": "నమస్కారం"}

    def warmup(self, languages: list[str] | None = None) -> None:
        for lang in languages or self.languages:
            try:
                self._synth_run(self.WARM_TEXT.get(lang, "hello"), lang)
            except Exception:  # noqa: BLE001
                log.warning("local voice warm-up failed for %s", lang)

    def _romanize(self, text: str) -> str:
        if self._uroman is None:
            import uroman

            self._uroman = uroman.Uroman()
        return self._uroman.romanize_string(text)

    def _prepare(self, text: str, language: str, vocab: set[str], tokenizer) -> str:
        if getattr(tokenizer, "is_uroman", False):
            text = self._romanize(text)
        text = text.lower() if language == "en" else text
        kept = "".join(ch if (ch in vocab or ch == " ") else " " for ch in text)
        return " ".join(kept.split())

    def _synth_run(self, text: str, language: str) -> np.ndarray:
        import torch

        tokenizer, model, device, vocab = self._get(language)
        prepared = self._prepare(text, language, vocab, tokenizer)
        if not prepared.strip():
            return np.zeros(0, dtype=np.float32)
        inputs = tokenizer(prepared, return_tensors="pt")
        if inputs["input_ids"].shape[-1] == 0:
            return np.zeros(0, dtype=np.float32)
        inputs = {k: v.to(device) for k, v in inputs.items()}
        with self._run_locks[language], torch.no_grad():
            torch.manual_seed(self.seed)
            waveform = model(**inputs).waveform
        return waveform[0].detach().float().cpu().numpy()

    def synthesize(self, text: str, language: str) -> tuple[bytes, str]:
        language = language if language in MMS_MODELS else "en"
        text = clean_for_speech(text)
        if not text:
            raise TTSError("nothing to speak")
        pieces: list[np.ndarray] = []
        pause = np.zeros(int(0.08 * self.sample_rate), dtype=np.float32)
        try:
            for script, chunk in script_runs(text, language):
                run_lang = "en" if script == "en" else language
                if script not in ("en", language) and script in MMS_MODELS:
                    run_lang = script  # e.g. a Devanagari word inside a Tamil answer
                spoken = spell_numbers(chunk, run_lang)
                audio = self._synth_run(spoken, run_lang)
                if audio.size:
                    if pieces:
                        pieces.append(pause)
                    pieces.append(audio)
        except TTSError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise TTSError("local voice failed") from exc
        if not pieces:
            raise TTSError("nothing speakable in the text")
        tail = np.zeros(int(0.12 * self.sample_rate), dtype=np.float32)
        return wav_bytes(np.concatenate(pieces + [tail]), self.sample_rate), "audio/wav"


# ---------------------------------------------------------------- natural local voice


class LocalVoice:
    """The app's "PC voice": the natural worker (Indic-TTS / Kokoro) with MMS as a local backup.

    Both run on this PC; nothing goes online. Health shows which engine is answering, and each
    switch to the backup is logged, so the lower-quality voice is never used silently.
    """

    id = "local"
    languages = ["en", "hi", "kn", "ta", "te"]

    def __init__(self, natural: Any | None, basic: Any) -> None:
        self.natural = natural
        self.basic = basic
        self.last_engine: str | None = None

    @property
    def natural_ready(self) -> bool:
        try:
            return bool(self.natural is not None and self.natural.ready)
        except Exception:  # noqa: BLE001
            return False

    @property
    def label(self) -> str:
        return "PC voice (natural)" if self.natural_ready else "PC voice (basic)"

    @property
    def engine(self) -> str:
        return "indic-tts+kokoro" if self.natural_ready else "mms-tts"

    @property
    def ready(self) -> bool:
        return self.natural_ready or bool(getattr(self.basic, "ready", True))

    def warmup(self, languages: list[str] | None = None) -> None:
        if self.natural is not None and hasattr(self.natural, "warmup") and self.natural.warmup():
            return
        log.warning("natural voice worker not available; loading the basic MMS voice")
        if hasattr(self.basic, "warmup"):
            self.basic.warmup(languages)

    def synthesize(self, text: str, language: str) -> tuple[bytes, str]:
        if self.natural is not None and self.natural_ready:
            try:
                out = self.natural.synthesize(text, language)
                self.last_engine = "natural"
                return out
            except TTSError as exc:
                log.warning("natural voice failed (%s); using the basic voice for this sentence", type(exc).__name__)
        self.last_engine = "basic"
        return self.basic.synthesize(text, language)


# ---------------------------------------------------------------- registry


class TTSRegistry:
    def __init__(self, default: str = "local") -> None:
        self.default = default
        self._engines: dict[str, TTSEngine] = {}

    def register(self, engine: TTSEngine) -> None:
        self._engines[engine.id] = engine

    def get(self, engine_id: str | None) -> TTSEngine:
        engine_id = engine_id or self.default
        if engine_id not in self._engines:
            raise TTSError(f"unknown voice '{engine_id}'")
        return self._engines[engine_id]

    def ids(self) -> list[str]:
        return list(self._engines)

    def describe(self) -> list[dict]:
        return [
            {"id": e.id, "label": e.label, "languages": list(e.languages)} for e in self._engines.values()
        ]

    def synthesize(self, text: str, language: str, voice: str | None = None) -> tuple[bytes, str]:
        return self.get(voice).synthesize(text, language)

    def synthesize_long(self, text: str, language: str, voice: str | None = None) -> tuple[bytes, str]:
        """Whole replies for /api/tts: one call online, sentence by sentence locally."""
        engine = self.get(voice)
        if engine.id != "local":
            return engine.synthesize(text, language)
        sentences = split_sentences(clean_for_speech(text)) or [text]
        chunks: list[np.ndarray] = []
        rate = 16000
        for sentence in sentences:
            try:
                audio, _mime = engine.synthesize(sentence, language)
            except TTSError:
                continue
            samples, rate = read_wav(audio)
            chunks.append(samples)
        if not chunks:
            raise TTSError("nothing speakable in the text")
        return wav_bytes(np.concatenate(chunks), rate), "audio/wav"
