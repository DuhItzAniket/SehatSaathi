"""Minimal client for the local TTS worker (speech_workers/tts_worker.py on 127.0.0.1:8791).

Standard library only, so the AI server can import or copy it. It matches the AI server's
TTSEngine protocol (``id``, ``label``, ``languages``, ``ready``, ``synthesize(text, language)
-> (wav_bytes, "audio/wav")``). Errors raise ``TTSWorkerError``, which subclasses the AI
server's ``TTSError`` when that module can be imported, so the server's existing
``except TTSError`` paths (per-sentence "tts_failed" events, /api/tts 503) handle it. There is
no fallback to another voice here; the caller decides what to tell the user. Text is never logged.

    from speech_workers.tts_client import LocalTTSWorkerEngine
    engine = LocalTTSWorkerEngine(engine_id="local")   # http://127.0.0.1:8791
    if engine.ready:
        wav, mime = engine.synthesize("नमस्ते", "hi")
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

try:  # inside the AI server process: reuse its error type
    from ai_server.tts import TTSError as _BaseError
except Exception:  # noqa: BLE001 - standalone use
    _BaseError = RuntimeError

WORKER_LANGUAGES = ["en", "hi", "kn", "ta", "te"]


class TTSWorkerError(_BaseError):
    pass


class LocalTTSWorkerEngine:
    id = "natural"
    label = "Natural local voice (Kokoro English, AI4Bharat Indic-TTS)"

    def __init__(self, base_url: str | None = None, timeout_s: float = 60.0, speed: float = 1.0,
                 engine_id: str | None = None, label: str | None = None) -> None:
        self.base_url = (base_url or os.environ.get("SEHAT_TTS_WORKER_URL") or "http://127.0.0.1:8791").rstrip("/")
        self.timeout_s = timeout_s
        self.speed = speed
        if engine_id:
            self.id = engine_id
        if label:
            self.label = label
        self._health: dict = {}
        self._health_at = 0.0

    def health(self, max_age_s: float = 2.0) -> dict:
        if time.monotonic() - self._health_at > max_age_s:
            try:
                with urllib.request.urlopen(f"{self.base_url}/health", timeout=2) as r:
                    self._health = json.loads(r.read())
            except (urllib.error.URLError, OSError, ValueError):
                self._health = {"ready": False, "loading": False, "languages": [], "unreachable": True}
            self._health_at = time.monotonic()
        return self._health

    @property
    def ready(self) -> bool:
        return bool(self.health().get("ready"))

    @property
    def languages(self) -> list[str]:
        # Languages the worker has loaded; the configured set while it is still starting.
        h = self.health()
        return list(h.get("languages") or ([] if h.get("unreachable") else WORKER_LANGUAGES))

    def warmup(self, timeout_s: float = 150.0) -> bool:
        """Wait while the worker is loading its models; False if it is not running or not ready."""
        deadline = time.monotonic() + timeout_s
        while True:
            h = self.health(max_age_s=0)
            if h.get("ready"):
                return True
            if h.get("unreachable") or not h.get("loading", False) or time.monotonic() > deadline:
                return False
            time.sleep(2)

    def synthesize(self, text: str, language: str, speed: float | None = None) -> tuple[bytes, str]:
        body = json.dumps({"text": text, "language": language, "speed": speed or self.speed}).encode("utf-8")
        req = urllib.request.Request(f"{self.base_url}/synthesize", data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                return r.read(), "audio/wav"
        except urllib.error.HTTPError as exc:
            try:
                detail = json.loads(exc.read()).get("detail", "")
            except Exception:  # noqa: BLE001
                detail = ""
            raise TTSWorkerError(f"TTS worker {exc.code}: {detail if isinstance(detail, str) else 'error'}") from exc
        except (urllib.error.URLError, OSError) as exc:
            raise TTSWorkerError("TTS worker unreachable") from exc
