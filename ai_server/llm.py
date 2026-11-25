"""Async streaming client for the local Ollama chat API."""

from __future__ import annotations

import json
import logging
import time
from collections.abc import AsyncIterator
from typing import Any

import httpx

from .config import Settings, normalize_model_name, resolve_llm_model
from .text import ThinkFilter

log = logging.getLogger("sehat.llm")


class LLMUnavailable(RuntimeError):
    """Ollama is unreachable, the model is missing, or the stream failed."""


class OllamaClient:
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.settings = settings
        self.base_url = settings.ollama_url.rstrip("/")
        self._transport = transport
        self._model: str | None = None
        self._models_checked_at = 0.0
        self._available: list[str] = []
        self._reachable = False
        self._no_think_models: set[str] = set()

    def _client(self, timeout: httpx.Timeout | float) -> httpx.AsyncClient:
        return httpx.AsyncClient(base_url=self.base_url, timeout=timeout, transport=self._transport)

    async def list_models(self) -> list[str]:
        async with self._client(5.0) as client:
            response = await client.get("/api/tags")
            response.raise_for_status()
            data = response.json()
        return [m.get("name") or m.get("model") for m in data.get("models", []) if m.get("name") or m.get("model")]

    async def refresh(self, max_age_s: float = 15.0) -> None:
        now = time.monotonic()
        if now - self._models_checked_at < max_age_s and self._models_checked_at:
            return
        self._models_checked_at = now
        try:
            self._available = await self.list_models()
            self._reachable = True
        except Exception:  # noqa: BLE001 - any failure means "not reachable"
            self._available = []
            self._reachable = False
        self._model = resolve_llm_model(self.settings.llm_model, self.settings.llm_fallbacks, self._available)

    @property
    def model(self) -> str:
        return self._model or self.settings.llm_model

    @property
    def ready(self) -> bool:
        return self._reachable and self._model is not None

    async def status(self) -> dict[str, Any]:
        await self.refresh()
        return {"model": self.model, "ready": self.ready, "reachable": self._reachable}

    def _payload(self, messages: list[dict[str, str]], num_predict: int | None, think: bool | None) -> dict:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "keep_alive": self.settings.llm_keep_alive,
            "options": {
                "temperature": self.settings.llm_temperature,
                "num_ctx": self.settings.llm_num_ctx,
                "num_predict": num_predict or self.settings.llm_num_predict,
                "top_p": 0.9,
                "repeat_penalty": 1.1,
            },
        }
        if think is not None:
            payload["think"] = think
        return payload

    async def stream_chat(
        self, messages: list[dict[str, str]], num_predict: int | None = None
    ) -> AsyncIterator[str]:
        """Yield reply text chunks. Thinking output is never yielded."""
        await self.refresh()
        if not self._reachable:
            raise LLMUnavailable("Ollama is not reachable. Start Ollama and try again.")
        if self._model is None:
            raise LLMUnavailable(
                f"No supported model is pulled in Ollama (wanted {self.settings.llm_model})."
            )
        think: bool | None = None if normalize_model_name(self.model) in self._no_think_models else False
        timeout = httpx.Timeout(self.settings.llm_timeout_s, connect=5.0)
        for attempt in range(2):
            payload = self._payload(messages, num_predict, think)
            think_filter = ThinkFilter()
            try:
                async with self._client(timeout) as client:
                    async with client.stream("POST", "/api/chat", json=payload) as response:
                        if response.status_code >= 400:
                            body = (await response.aread()).decode("utf-8", "replace")[:300]
                            if think is not None and "think" in body.lower() and attempt == 0:
                                # older/other models reject the think flag: retry without it
                                self._no_think_models.add(normalize_model_name(self.model))
                                think = None
                                continue
                            if response.status_code == 404:
                                self._models_checked_at = 0.0
                            raise LLMUnavailable(f"Ollama returned HTTP {response.status_code}.")
                        async for line in response.aiter_lines():
                            if not line.strip():
                                continue
                            try:
                                data = json.loads(line)
                            except json.JSONDecodeError:
                                continue
                            if data.get("error"):
                                raise LLMUnavailable("Ollama reported an error while generating.")
                            content = (data.get("message") or {}).get("content") or ""
                            if content:
                                text = think_filter.feed(content)
                                if text:
                                    yield text
                            if data.get("done"):
                                break
                        tail = think_filter.flush()
                        if tail:
                            yield tail
                        return
            except LLMUnavailable:
                raise
            except (httpx.HTTPError, OSError) as exc:
                self._models_checked_at = 0.0
                raise LLMUnavailable("Lost the connection to Ollama.") from exc

    async def complete(self, messages: list[dict[str, str]], num_predict: int | None = None) -> str:
        parts = [chunk async for chunk in self.stream_chat(messages, num_predict=num_predict)]
        return "".join(parts)

    async def warmup(self) -> bool:
        """Load the model into memory so the first real answer is fast."""
        try:
            await self.refresh(max_age_s=0)
            if not self.ready:
                return False
            from .prompts import build_messages

            async with self._client(httpx.Timeout(180.0, connect=5.0)) as client:
                payload = {
                    "model": self.model,
                    # the real system prompt, so a long prompt is processed once before the first question
                    "messages": build_messages("Hello", "en"),
                    "stream": False,
                    "keep_alive": self.settings.llm_keep_alive,
                    "options": {"num_predict": 1, "num_ctx": self.settings.llm_num_ctx},
                    "think": False,
                }
                response = await client.post("/api/chat", json=payload)
                return response.status_code < 400
        except Exception:  # noqa: BLE001
            log.warning("LLM warm-up failed")
            return False
