"""FastAPI app for the SehatSaathi PC AI server (contract: docs/ai/API_CONTRACT.md).

Privacy: request bodies, transcripts, replies and audio are never logged or written
to disk. Only stage timings, sizes and error types are logged.
"""

from __future__ import annotations

import asyncio
import json
import logging
import mimetypes
import threading
import time
import traceback
from collections.abc import AsyncIterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse
from starlette.datastructures import Headers, UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from .asr import ASRError, AudioDecodeError, AudioTooLong, build_asr
from .config import (
    LANGUAGES,
    MAX_AUDIO_BYTES,
    MAX_HISTORY_ITEM_CHARS,
    MAX_HISTORY_ITEMS,
    MAX_JSON_BODY_BYTES,
    MAX_MESSAGE_CHARS,
    MAX_TTS_CHARS,
    SCREENS,
    VERSION,
    Settings,
    load_settings,
)
from .intents import IntentDetector
from .llm import OllamaClient
from .pipeline import Pipeline, TurnRequest
from .rag import E5Embedder, KnowledgeBase
from .tts import EdgeEngine, LocalVoice, MMSEngine, TTSError, TTSRegistry
from .wake import WAKE_PROMPT, split_wake

log = logging.getLogger("sehat.server")

HEARTBEAT_S = 10.0
ALLOWED_ORIGINS = [
    "capacitor://localhost",
    "https://localhost",
    "http://localhost",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
# localhost/127.0.0.1 on any port, and private LAN ranges 192.168.*, 10.*, 172.16-31.*
ORIGIN_REGEX = (
    r"^(https?|capacitor)://("
    r"localhost|127\.0\.0\.1|"
    r"192\.168\.\d{1,3}\.\d{1,3}|"
    r"10\.\d{1,3}\.\d{1,3}\.\d{1,3}|"
    r"172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}"
    r")(:\d{1,5})?$"
)
AUDIO_TYPES = {
    "audio/webm", "audio/ogg", "audio/mp4", "audio/aac", "audio/mpeg", "audio/wav",
    # common aliases sent by browsers, Android recorders and tools
    "audio/x-wav", "audio/wave", "audio/vnd.wave", "audio/x-m4a", "audio/m4a", "audio/mp3", "audio/3gpp",
    "audio/opus", "audio/flac", "audio/x-flac", "audio/amr", "video/webm", "video/mp4", "application/octet-stream",
}
VOICE_UPLOAD_LIMIT = MAX_AUDIO_BYTES + 256 * 1024  # audio plus the small form fields

for _ext, _type in {".js": "application/javascript", ".mjs": "application/javascript", ".css": "text/css",
                    ".svg": "image/svg+xml", ".json": "application/json", ".webmanifest": "application/manifest+json",
                    ".wasm": "application/wasm", ".onnx": "application/octet-stream"}.items():
    mimetypes.add_type(_type, _ext)  # Windows registry sometimes maps .js to text/plain


# ---------------------------------------------------------------- errors / helpers


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def exc_summary(exc: BaseException) -> str:
    """Exception type and location only: messages may contain user text."""
    frames = traceback.extract_tb(exc.__traceback__)
    where = f" at {Path(frames[-1].filename).name}:{frames[-1].lineno}" if frames else ""
    return f"{type(exc).__name__}{where}"


def sse(event: str, data: dict) -> bytes:
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"event: {event}\ndata: {payload}\n\n".encode("utf-8")


async def sse_stream(events: AsyncIterator[tuple[str, dict]], heartbeat_s: float = HEARTBEAT_S,
                     label: str = "turn") -> AsyncIterator[bytes]:
    """Serialise (event, data) tuples as SSE, adding comment heartbeats when idle."""
    queue: asyncio.Queue = asyncio.Queue()
    end = object()
    state = {"terminal": False}

    async def pump() -> None:
        try:
            async for name, data in events:
                if name in ("done", "error"):
                    state["terminal"] = True
                await queue.put((name, data))
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            log.error("%s stream failed: %s", label, exc_summary(exc))
            if not state["terminal"]:
                await queue.put(("error", {"code": "llm_unavailable", "message": "The answer could not be generated."}))
        finally:
            await queue.put(end)

    task = asyncio.create_task(pump())
    try:
        yield b": stream open\n\n"
        while True:
            try:
                item = await asyncio.wait_for(queue.get(), timeout=heartbeat_s)
            except asyncio.TimeoutError:
                yield b": keep-alive\n\n"
                continue
            if item is end:
                break
            name, data = item
            yield sse(name, data)
    finally:
        if not task.done():
            task.cancel()
            try:
                await task
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass
        aclose = getattr(events, "aclose", None)
        if aclose is not None:
            try:
                await aclose()
            except Exception:  # noqa: BLE001
                pass


SSE_HEADERS = {"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"}


async def read_limited(request: Request, limit: int) -> bytes:
    length = request.headers.get("content-length")
    if length:
        try:
            if int(length) > limit:
                raise ApiError(413, "bad_request", "The request is too large.")
        except ValueError as exc:
            raise ApiError(400, "bad_request", "Invalid Content-Length.") from exc
    chunks: list[bytes] = []
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            raise ApiError(413, "bad_request", "The request is too large.")
        chunks.append(chunk)
    return b"".join(chunks)


def parse_language(value: Any, field: str = "language") -> str:
    if not isinstance(value, str) or not value.strip():
        raise ApiError(400, "bad_request", f"'{field}' must be one of {', '.join(LANGUAGES)}.")
    code = value.strip().lower().replace("_", "-").split("-")[0]
    if code not in LANGUAGES:
        raise ApiError(400, "bad_request", f"'{field}' must be one of {', '.join(LANGUAGES)}.")
    return code


def parse_history(value: Any) -> list[dict[str, str]]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ApiError(400, "bad_request", "'history' must be a list.")
    if len(value) > MAX_HISTORY_ITEMS:
        raise ApiError(400, "bad_request", f"'history' may hold at most {MAX_HISTORY_ITEMS} items.")
    out: list[dict[str, str]] = []
    for item in value:
        if not isinstance(item, dict):
            raise ApiError(400, "bad_request", "Each history item must be an object.")
        role = item.get("role")
        content = item.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str):
            raise ApiError(400, "bad_request", "History items need role user|assistant and text content.")
        if len(content) > MAX_HISTORY_ITEM_CHARS:
            raise ApiError(400, "bad_request", f"History items may be at most {MAX_HISTORY_ITEM_CHARS} characters.")
        out.append({"role": role, "content": content})
    return out


def parse_bool(value: Any, default: bool = False) -> bool:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("true", "1", "yes", "on"):
            return True
        if v in ("false", "0", "no", "off"):
            return False
    raise ApiError(400, "bad_request", "'speak' must be true or false.")


def parse_screen(value: Any) -> str:
    if value is None or value == "":
        return "chat"
    if not isinstance(value, str) or value not in SCREENS:
        raise ApiError(400, "bad_request", f"'screen' must be one of {', '.join(SCREENS)}.")
    return value


def base_mime(value: str | None) -> str:
    return (value or "").split(";")[0].strip().lower()


# ---------------------------------------------------------------- services


class Services:
    """All long-lived components. Tests inject fakes for the heavy ones."""

    def __init__(
        self,
        settings: Settings,
        *,
        llm: Any = None,
        kb: Any = None,
        embedder: Any = None,
        intents: Any = None,
        tts: TTSRegistry | None = None,
        asr: Any = None,
        translator: Any = None,
    ) -> None:
        self.settings = settings
        self.embedder = embedder
        self.llm = llm
        self.kb = kb
        self.intents = intents
        self.tts = tts
        self.asr = asr
        self.translator = translator
        self.pipeline = Pipeline(settings, llm, kb, intents, tts, translator=translator)
        # several workers so a slow GPU engine cannot starve the CPU (IndicConformer) languages
        self.asr_pool = ThreadPoolExecutor(max_workers=6, thread_name_prefix="sehat-asr")
        self.warm: dict[str, Any] = {"state": "idle", "steps": {}}
        self._warm_thread: threading.Thread | None = None

    @classmethod
    def build(cls, settings: Settings) -> "Services":
        embedder = E5Embedder(settings.embed_model, device="cpu")
        kb = KnowledgeBase(settings.kb_dir, embedder, cache_dir=settings.cache_dir)
        intents = IntentDetector(
            settings.exemplars_path, embedder, threshold=settings.intent_threshold, margin=settings.intent_margin,
            cache_dir=settings.cache_dir,
        )
        tts = TTSRegistry(default=settings.tts_default)
        natural = None
        try:  # natural local voice worker (speech_workers/tts_worker.py on 127.0.0.1:8791)
            from speech_workers.tts_client import LocalTTSWorkerEngine

            natural = LocalTTSWorkerEngine(engine_id="natural")
        except Exception as exc:  # noqa: BLE001
            log.warning("natural voice client unavailable: %s", exc_summary(exc))
        tts.register(LocalVoice(natural, MMSEngine(device=settings.tts_local_device)))
        tts.register(EdgeEngine())
        translator = None
        if settings.pivot_langs:
            from .translate import NLLBTranslator

            translator = NLLBTranslator(settings.translate_model)
        return cls(
            settings,
            llm=OllamaClient(settings),
            kb=kb,
            embedder=embedder,
            intents=intents,
            tts=tts,
            asr=build_asr(settings),
            translator=translator,
        )

    # ------------------------------------------------------------ warm-up
    def start_warmup(self) -> None:
        if self._warm_thread and self._warm_thread.is_alive():
            return
        self._warm_thread = threading.Thread(target=self._warmup, name="sehat-warmup", daemon=True)
        self._warm_thread.start()

    def _step(self, name: str, fn) -> None:
        started = time.perf_counter()
        self.warm["steps"][name] = {"state": "running"}
        try:
            result = fn()
            ok = result is not False
            self.warm["steps"][name] = {"state": "done" if ok else "failed",
                                        "ms": int((time.perf_counter() - started) * 1000)}
        except Exception as exc:  # noqa: BLE001
            self.warm["steps"][name] = {"state": "failed", "error": type(exc).__name__,
                                        "ms": int((time.perf_counter() - started) * 1000)}
            log.warning("warm-up step %s failed: %s", name, exc_summary(exc))
        log.info("warm-up %s: %s", name, self.warm["steps"][name])

    def _warmup(self) -> None:
        self.warm["state"] = "running"
        self.warm["started"] = time.time()
        if self.llm is not None and hasattr(self.llm, "warmup"):
            self._step("llm", lambda: asyncio.run(self.llm.warmup()))
        if self.kb is not None:
            self._step("knowledge", lambda: self.kb.refresh(force=True))
        if self.embedder is not None and hasattr(self.embedder, "encode_queries"):
            # cached KB/intent vectors skip the model load, so load it explicitly for query embedding
            self._step("embedder", lambda: self.embedder.encode_queries(["warm up"]) is not None)
        if self.intents is not None and hasattr(self.intents, "warmup"):
            self._step("intents", self.intents.warmup)
        red_flags = getattr(self.pipeline, "red_flags", None)
        if red_flags is not None and red_flags.enabled:
            self._step("red_flags", red_flags.warmup)
        if self.asr is not None and hasattr(self.asr, "warmup"):
            self._step("asr", self.asr.warmup)
        local = None
        try:
            local = self.tts.get("local") if self.tts else None
        except TTSError:
            local = None
        if local is not None and hasattr(local, "warmup"):
            self._step("tts_local", local.warmup)
        if self.translator is not None and hasattr(self.translator, "warmup"):
            self._step("translate", self.translator.warmup)
        if self.llm is not None and hasattr(self.llm, "warmup"):
            # loading the speech and embedding models can push the LLM's CPU-side layers out of RAM;
            # touch them once more so the first real question is not the slow one
            self._step("llm_again", lambda: asyncio.run(self.llm.warmup()))
        self.warm["state"] = "done"
        self.warm["ms"] = int((time.time() - self.warm["started"]) * 1000)

    def shutdown(self) -> None:
        self.pipeline.shutdown()
        self.asr_pool.shutdown(wait=False, cancel_futures=True)


# ---------------------------------------------------------------- app


class PrivateNetworkAccess:
    """Answer Chrome's Private Network Access preflights (Access-Control-Request-Private-Network)."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("method") != "OPTIONS":
            await self.app(scope, receive, send)
            return
        wants = any(k.lower() == b"access-control-request-private-network" for k, _ in scope.get("headers", []))
        if not wants:
            await self.app(scope, receive, send)
            return

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.append((b"access-control-allow-private-network", b"true"))
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_wrapper)


class InMemoryMultiPartParser(MultiPartParser):
    # keep uploaded audio in memory: never spool personal audio to a temporary file
    spool_max_size = VOICE_UPLOAD_LIMIT + 1024 * 1024


def create_app(settings: Settings | None = None, services: Services | None = None) -> FastAPI:
    settings = settings or (services.settings if services else load_settings())
    services = services or Services.build(settings)
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if settings.warmup:
            services.start_warmup()
        try:
            yield
        finally:
            services.shutdown()

    app = FastAPI(title="SehatSaathi AI server", version=VERSION, lifespan=lifespan, docs_url="/api/docs",
                  redoc_url=None, openapi_url="/api/openapi.json")
    app.state.services = services
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_origin_regex=ORIGIN_REGEX,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
        allow_credentials=False,
        max_age=600,
    )
    app.add_middleware(PrivateNetworkAccess)

    @app.exception_handler(ApiError)
    async def _api_error(_request: Request, exc: ApiError):
        return JSONResponse({"code": exc.code, "message": exc.message}, status_code=exc.status)

    # ------------------------------------------------------------ health
    @app.get("/api/health")
    async def health():
        llm_status = {"model": settings.llm_model, "ready": False}
        if services.llm is not None:
            try:
                llm_status = await services.llm.status()
            except Exception:  # noqa: BLE001
                llm_status = {"model": settings.llm_model, "ready": False, "reachable": False}
        asr_status = services.asr.describe() if services.asr is not None else {"engine": "none", "ready": False}
        tts_status = {
            "default": services.tts.default if services.tts else settings.tts_default,
            "engines": services.tts.describe() if services.tts else [],
        }
        try:
            local_voice = services.tts.get("local") if services.tts else None
        except TTSError:
            local_voice = None
        if local_voice is not None and hasattr(local_voice, "engine"):
            tts_status["local_engine"] = local_voice.engine  # "indic-tts+kokoro" or the basic "mms-tts"
        kb_info: dict[str, Any] = {}
        if services.kb is not None:
            kb_info = {"entries": len(services.kb.entries), "passages": len(services.kb.passages),
                       "dense": getattr(services.kb, "dense_ready", False)}
        return {
            "status": "ok",
            "version": VERSION,
            "llm": llm_status,
            "asr": asr_status,
            "tts": tts_status,
            "languages": list(LANGUAGES),
            "kb": kb_info,
            "pivot_languages": sorted(settings.pivot_langs),
            "warmup": {k: v for k, v in services.warm.items() if k != "started"},
        }

    # ------------------------------------------------------------ chat
    async def _json_body(request: Request) -> dict:
        raw = await read_limited(request, MAX_JSON_BODY_BYTES)
        try:
            data = json.loads(raw.decode("utf-8") or "null")
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ApiError(400, "bad_request", "The body must be JSON.") from exc
        if not isinstance(data, dict):
            raise ApiError(400, "bad_request", "The body must be a JSON object.")
        return data

    def _voice(value: Any) -> str:
        if value is None or value == "":
            return services.tts.default if services.tts else settings.tts_default
        ids = services.tts.ids() if services.tts else []
        if not isinstance(value, str) or value not in ids:
            raise ApiError(400, "bad_request", f"'voice' must be one of {', '.join(ids)}.")
        return value

    def _message(value: Any) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ApiError(400, "bad_request", "'message' must be non-empty text.")
        if len(value) > MAX_MESSAGE_CHARS:
            raise ApiError(400, "bad_request", f"'message' may be at most {MAX_MESSAGE_CHARS} characters.")
        return value.strip()

    @app.post("/api/chat")
    async def chat(request: Request):
        data = await _json_body(request)
        turn = TurnRequest(
            message=_message(data.get("message")),
            language=parse_language(data.get("language", "en")),
            history=parse_history(data.get("history")),
            speak=parse_bool(data.get("speak"), False),
            voice=_voice(data.get("voice")),
            screen=parse_screen(data.get("screen")),
            auto_language=parse_bool(data.get("auto_language"), True),
        )
        started = time.perf_counter()
        log.info("chat request lang=%s speak=%s voice=%s chars=%d history=%d", turn.language, turn.speak,
                 turn.voice, len(turn.message), len(turn.history))
        events = services.pipeline.run(turn, started=started)
        return StreamingResponse(sse_stream(events, label="chat"), media_type="text/event-stream",
                                 headers=SSE_HEADERS)

    # ------------------------------------------------------------ voice
    @app.post("/api/voice")
    async def voice(request: Request):
        content_type = request.headers.get("content-type", "")
        if "multipart/form-data" not in content_type.lower():
            raise ApiError(415, "bad_request", "Send multipart/form-data with an 'audio' file.")
        raw = await read_limited(request, VOICE_UPLOAD_LIMIT)

        async def body_stream():
            yield raw
            yield b""

        try:
            parser = InMemoryMultiPartParser(Headers(raw=request.headers.raw), body_stream(), max_files=1,
                                             max_fields=12, max_part_size=64 * 1024)
            form = await parser.parse()
        except MultiPartException as exc:
            raise ApiError(400, "bad_request", "The form could not be read.") from exc
        del raw
        upload = form.get("audio")
        if not isinstance(upload, UploadFile):
            raise ApiError(400, "bad_request", "Missing the 'audio' file.")
        audio = await upload.read()
        await upload.close()
        mime = base_mime(upload.content_type) or "application/octet-stream"
        if mime not in AUDIO_TYPES and not mime.startswith("audio/"):
            raise ApiError(415, "bad_request", "Unsupported audio type.")
        if not audio:
            raise ApiError(400, "bad_request", "The audio file is empty.")
        if len(audio) > MAX_AUDIO_BYTES:
            raise ApiError(413, "bad_request", "Audio may be at most 10 MB.")
        history_raw = form.get("history")
        try:
            history_value = json.loads(history_raw) if isinstance(history_raw, str) and history_raw.strip() else []
        except json.JSONDecodeError as exc:
            raise ApiError(400, "bad_request", "'history' must be a JSON list.") from exc
        turn = TurnRequest(
            message="",
            language=parse_language(form.get("language") or "en"),
            history=parse_history(history_value),
            speak=parse_bool(form.get("speak"), False),
            voice=_voice(form.get("voice")),
            screen=parse_screen(form.get("screen")),
            auto_language=parse_bool(form.get("auto_language"), True),
        )
        wake = parse_bool(form.get("wake"), False)
        started = time.perf_counter()
        log.info("voice request lang=%s speak=%s voice=%s bytes=%d type=%s history=%d wake=%s", turn.language,
                 turn.speak, turn.voice, len(audio), mime, len(turn.history), wake)
        return StreamingResponse(sse_stream(_voice_events(audio, mime, turn, started, wake), label="voice"),
                                 media_type="text/event-stream", headers=SSE_HEADERS)

    async def _wake_prompt(turn: TurnRequest, timing: dict, started: float):
        """The wake word alone: answer with a short spoken prompt and wait for the question."""
        loop = asyncio.get_running_loop()
        prompt = WAKE_PROMPT.get(turn.language, WAKE_PROMPT["en"])
        yield "intent", {"intent": "wake", "action": None, "confidence": 1.0}
        yield "token", {"text": prompt}
        if turn.speak and services.tts is not None:
            try:
                audio_b64, mime_out = await loop.run_in_executor(
                    services.pipeline.tts_pool, services.pipeline._synth, prompt, turn.language, turn.voice)
                yield "sentence", {"index": 0, "text": prompt, "audio": audio_b64, "mime": mime_out}
            except TTSError:
                yield "sentence", {"index": 0, "text": prompt, "audio": "", "mime": "", "error": "tts_failed"}
            timing["tts_first_audio"] = int((time.perf_counter() - started) * 1000)
        yield "sources", {"items": []}
        yield "actions", {"items": []}
        timing.update({"retrieval": 0, "llm_first_token": 0, "total": int((time.perf_counter() - started) * 1000)})
        yield "done", {"reply": prompt, "emergency": False, "timing_ms": timing, "language": turn.language,
                       "wake": True, "awaiting_question": True}

    async def _voice_events(audio: bytes, mime: str, turn: TurnRequest, started: float, wake: bool = False):
        loop = asyncio.get_running_loop()
        if services.asr is None:
            yield "error", {"code": "asr_failed", "message": "Speech recognition is not available."}
            return
        selected = turn.language
        transcribe = services.asr.transcribe
        if turn.auto_language and hasattr(services.asr, "transcribe_auto"):
            transcribe = services.asr.transcribe_auto
        spotted: bool | None = None  # wake mode: result of keyword spotting + transcript check
        try:
            if wake and hasattr(services.asr, "transcribe_wake"):
                result, spotted = await asyncio.wait_for(
                    loop.run_in_executor(services.asr_pool, services.asr.transcribe_wake, audio, mime,
                                         turn.language, turn.auto_language),
                    timeout=settings.asr_timeout_s)
            else:
                result = await asyncio.wait_for(
                    loop.run_in_executor(services.asr_pool, transcribe, audio, mime, turn.language),
                    timeout=settings.asr_timeout_s)
        except asyncio.TimeoutError:
            log.warning("voice ASR timed out after %.0f s (GPU busy?)", settings.asr_timeout_s)
            yield "error", {"code": "asr_failed", "message": "Speech recognition is taking too long. Please try again."}
            return
        except AudioTooLong:
            yield "error", {"code": "bad_request", "message": "Please keep voice messages under 60 seconds."}
            return
        except AudioDecodeError:
            yield "error", {"code": "asr_failed", "message": "The recording could not be read. Please try again."}
            return
        except Exception as exc:  # noqa: BLE001 - ASRError, CUDA problems, ...
            log.warning("voice ASR failed: %s", exc_summary(exc))
            yield "error", {"code": "asr_failed", "message": "Speech recognition failed. Please try again."}
            return
        finally:
            audio = b""  # noqa: F841 - drop the reference to the recording early
        text = (result.text or "").strip()
        no_speech = bool(result.no_speech or not text)
        spoken = result.language if getattr(result, "language", None) in LANGUAGES else selected
        turn.language = spoken
        timing = {"asr": int(sum(result.timing_ms.values())), "decode": int(result.timing_ms.get("decode", 0)),
                  "lid": int(result.timing_ms.get("lid", 0))}
        if wake:
            if spotted is not None:  # the router already found the wake word and cut it off
                found, rest = spotted, (text if spotted else "")
            else:
                found, rest = (False, "") if no_speech else split_wake(text)
            if not found:
                # overheard speech that is not addressed to the assistant: return nothing of it
                timing.update({"retrieval": 0, "llm_first_token": 0, "tts_first_audio": 0,
                               "total": int((time.perf_counter() - started) * 1000)})
                log.info("wake check: not addressed (duration_s=%.1f)", result.duration_s)
                yield "transcript", {"text": "", "language": spoken, "selected_language": selected,
                                     "no_speech": no_speech, "wake": False}
                yield "done", {"reply": "", "emergency": False, "timing_ms": timing, "wake": False}
                return
            log.info("wake word heard lang=%s question=%s", spoken, bool(rest))
            yield "transcript", {"text": rest, "language": spoken, "selected_language": selected,
                                 "no_speech": False, "wake": True}
            if not rest:
                async for event in _wake_prompt(turn, timing, started):
                    yield event
                return
            text = rest
        else:
            yield "transcript", {"text": text, "language": spoken, "selected_language": selected,
                                 "no_speech": no_speech}
        if no_speech:
            timing.update({"retrieval": 0, "llm_first_token": 0, "tts_first_audio": 0,
                           "total": int((time.perf_counter() - started) * 1000)})
            log.info("voice turn no_speech duration_s=%.1f timing=%s", result.duration_s, timing)
            yield "done", {"reply": "", "emergency": False, "timing_ms": timing}
            return
        turn.message = text[:MAX_MESSAGE_CHARS]
        async for event in services.pipeline.run(turn, timing=timing, started=started):
            yield event

    # ------------------------------------------------------------ asr / tts
    @app.post("/api/asr")
    async def asr(request: Request, language: str = "en"):
        lang = parse_language(language)
        mime = base_mime(request.headers.get("content-type")) or "application/octet-stream"
        if mime not in AUDIO_TYPES and not mime.startswith("audio/"):
            raise ApiError(415, "bad_request", "Unsupported audio type.")
        audio = await read_limited(request, MAX_AUDIO_BYTES)
        if not audio:
            raise ApiError(400, "bad_request", "The audio body is empty.")
        if services.asr is None:
            raise ApiError(503, "asr_failed", "Speech recognition is not available.")
        loop = asyncio.get_running_loop()
        try:
            result = await asyncio.wait_for(
                loop.run_in_executor(services.asr_pool, services.asr.transcribe, audio, mime, lang),
                timeout=settings.asr_timeout_s)
        except asyncio.TimeoutError as exc:
            log.warning("ASR timed out after %.0f s (GPU busy?)", settings.asr_timeout_s)
            raise ApiError(503, "asr_failed", "Speech recognition is taking too long.") from exc
        except AudioTooLong as exc:
            raise ApiError(413, "bad_request", "Please keep recordings under 60 seconds.") from exc
        except AudioDecodeError as exc:
            raise ApiError(422, "asr_failed", "The recording could not be read.") from exc
        except Exception as exc:  # noqa: BLE001
            log.warning("ASR failed: %s", exc_summary(exc))
            raise ApiError(503, "asr_failed", "Speech recognition failed.") from exc
        finally:
            audio = b""  # noqa: F841
        log.info("asr lang=%s duration_s=%.1f timing=%s", lang, result.duration_s, result.timing_ms)
        text = (result.text or "").strip()
        return {"text": text, "language": lang, "no_speech": bool(result.no_speech or not text),
                "duration_s": result.duration_s, "timing_ms": result.timing_ms}

    @app.post("/api/tts")
    async def tts(request: Request):
        data = await _json_body(request)
        text = data.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ApiError(400, "bad_request", "'text' must be non-empty.")
        if len(text) > MAX_TTS_CHARS:
            raise ApiError(400, "bad_request", f"'text' may be at most {MAX_TTS_CHARS} characters.")
        lang = parse_language(data.get("language", "en"))
        voice_id = _voice(data.get("voice"))
        loop = asyncio.get_running_loop()
        started = time.perf_counter()
        try:
            audio, mime = await loop.run_in_executor(services.pipeline.tts_pool, services.tts.synthesize_long,
                                                     text, lang, voice_id)
        except TTSError as exc:
            status = 502 if voice_id == "online" else 503
            raise ApiError(status, "tts_failed", "The voice could not be generated.") from exc
        except Exception as exc:  # noqa: BLE001
            log.warning("TTS failed: %s", exc_summary(exc))
            raise ApiError(503, "tts_failed", "The voice could not be generated.") from exc
        log.info("tts voice=%s lang=%s chars=%d bytes=%d ms=%d", voice_id, lang, len(text), len(audio),
                 int((time.perf_counter() - started) * 1000))
        return Response(content=audio, media_type=mime, headers={"Cache-Control": "no-store"})

    # ------------------------------------------------------------ knowledge base
    @app.get("/api/kb")
    async def kb_list(kind: str | None = None, language: str | None = None):
        if kind not in (None, "", "scheme", "health"):
            raise ApiError(400, "bad_request", "'kind' must be scheme or health.")
        lang = parse_language(language) if language else None
        if services.kb is None:
            return {"items": []}
        loop = asyncio.get_running_loop()
        items = await loop.run_in_executor(services.pipeline.cpu_pool, services.kb.list, kind or None, lang)
        return {"items": items}

    @app.get("/api/kb/{entry_id}")
    async def kb_item(entry_id: str, language: str | None = None):
        lang = parse_language(language) if language else None
        if services.kb is None:
            raise ApiError(404, "not_found", "No such entry.")
        loop = asyncio.get_running_loop()
        entry = await loop.run_in_executor(services.pipeline.cpu_pool, services.kb.localised, entry_id, lang)
        if entry is None:
            raise ApiError(404, "not_found", "No such entry.")
        return JSONResponse(entry)

    @app.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
    async def api_not_found(rest: str):
        raise ApiError(404, "not_found", "Unknown API path.")

    # ------------------------------------------------------------ the app itself (mobile/dist)
    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str):
        dist = Path(settings.mobile_dist)
        index = dist / "index.html"
        if not index.is_file():
            return HTMLResponse(_landing_page(), status_code=200)
        if full_path:
            try:
                candidate = (dist / full_path).resolve()
                root = dist.resolve()
                if candidate.is_file() and (candidate == root or root in candidate.parents):
                    media_type = mimetypes.guess_type(candidate.name)[0]
                    headers = {"Cache-Control": "public, max-age=3600"} if "assets" in candidate.parts else {}
                    return FileResponse(candidate, media_type=media_type, headers=headers)
            except (OSError, ValueError):
                pass
        return FileResponse(index, media_type="text/html", headers={"Cache-Control": "no-cache"})

    return app


def _landing_page() -> str:
    return (
        "<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'>"
        "<title>SehatSaathi AI server</title><body style='font-family:system-ui;margin:2rem;max-width:40rem'>"
        "<h1>SehatSaathi AI server is running</h1><p>The phone app is not built yet (mobile/dist is missing). "
        "Build it with <code>npm run build</code> in <code>mobile/</code>, then reload this page.</p>"
        "<p>Status: <a href='/api/health'>/api/health</a></p></body></html>"
    )


_APP: FastAPI | None = None


def __getattr__(name: str):  # lazily build `app` for "uvicorn ai_server.main:app"
    global _APP
    if name == "app":
        if _APP is None:
            _APP = create_app()
        return _APP
    raise AttributeError(name)
