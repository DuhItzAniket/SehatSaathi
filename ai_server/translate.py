"""Optional translate-pivot (NLLB-200 distilled 600M) for languages listed in SEHAT_PIVOT_LANGS.

In pivot mode the user's text is translated to English, the LLM answers in English, and
each finished English sentence is translated back before it is streamed and spoken.
The model is loaded lazily on first use, so it costs nothing when no pivot is configured.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Protocol

log = logging.getLogger("sehat.translate")

NLLB_CODES = {
    "en": "eng_Latn",
    "hi": "hin_Deva",
    "kn": "kan_Knda",
    "ta": "tam_Taml",
    "te": "tel_Telu",
}


class Translator(Protocol):
    def translate(self, text: str, source: str, target: str) -> str: ...


class TranslationError(RuntimeError):
    pass


class NLLBTranslator:
    def __init__(self, model_name: str = "facebook/nllb-200-distilled-600M", device: str = "cpu") -> None:
        # cpu by default for the same cuDNN reason as the local TTS (see config.tts_local_device)
        self.model_name = model_name
        self.device_pref = device
        self._tokenizer = None
        self._model = None
        self._device = "cpu"
        self._lock = threading.Lock()
        self.load_ms: float | None = None

    @property
    def ready(self) -> bool:
        return self._model is not None

    def _ensure(self) -> None:
        if self._model is not None:
            return
        with self._lock:
            if self._model is not None:
                return
            start = time.perf_counter()
            try:
                import torch
                from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

                device = self.device_pref
                if device == "auto":
                    device = "cpu"
                    if torch.cuda.is_available():
                        free, _ = torch.cuda.mem_get_info()
                        if free > 2.5 * 1024**3:
                            device = "cuda"
                try:
                    self._tokenizer = AutoTokenizer.from_pretrained(self.model_name, local_files_only=True)
                    model = AutoModelForSeq2SeqLM.from_pretrained(self.model_name, local_files_only=True)
                except Exception:  # noqa: BLE001
                    self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
                    model = AutoModelForSeq2SeqLM.from_pretrained(self.model_name)
                if device == "cuda":
                    model = model.half()
                self._model = model.to(device).eval()
                self._device = device
            except Exception as exc:  # noqa: BLE001
                raise TranslationError("translation model could not be loaded") from exc
            self.load_ms = (time.perf_counter() - start) * 1000
            log.info("NLLB loaded on %s in %.0f ms", self._device, self.load_ms)

    def translate(self, text: str, source: str, target: str) -> str:
        text = (text or "").strip()
        if not text or source == target:
            return text
        if source not in NLLB_CODES or target not in NLLB_CODES:
            raise TranslationError("unsupported language")
        self._ensure()
        import torch

        tokenizer = self._tokenizer
        with self._lock:
            tokenizer.src_lang = NLLB_CODES[source]
            inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=400).to(self._device)
            forced = tokenizer.convert_tokens_to_ids(NLLB_CODES[target])
            with torch.no_grad():
                output = self._model.generate(
                    **inputs, forced_bos_token_id=forced, max_new_tokens=400, num_beams=2
                )
            return tokenizer.batch_decode(output, skip_special_tokens=True)[0].strip()

    def warmup(self) -> None:
        self._ensure()
