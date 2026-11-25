"""Ollama streaming client against a mocked HTTP transport (no Ollama needed)."""

from __future__ import annotations

import asyncio
import json

import httpx
import pytest

from ai_server.config import Settings, resolve_llm_model
from ai_server.llm import LLMUnavailable, OllamaClient


def _lines(*parts: str, done: bool = True) -> bytes:
    rows = [json.dumps({"message": {"role": "assistant", "content": p}, "done": False}) for p in parts]
    if done:
        rows.append(json.dumps({"message": {"role": "assistant", "content": ""}, "done": True}))
    return ("\n".join(rows) + "\n").encode("utf-8")


def _transport(tags: list[str], chat_handler):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": t} for t in tags]})
        if request.url.path == "/api/chat":
            return chat_handler(request)
        return httpx.Response(404)

    return httpx.MockTransport(handler)


def _collect(client: OllamaClient, messages=None) -> str:
    async def run():
        return "".join([c async for c in client.stream_chat(messages or [{"role": "user", "content": "hi"}])])

    return asyncio.run(run())


def test_stream_sends_think_false_and_strips_think_blocks():
    seen = {}

    def chat(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, content=_lines("<think>plan", " more</think>Rest", " and drink water."))

    client = OllamaClient(Settings(), transport=_transport(["gemma4:e4b"], chat))
    assert _collect(client) == "Rest and drink water."
    assert seen["think"] is False
    assert seen["keep_alive"] == "24h"
    assert seen["options"]["temperature"] == 0.3 and seen["options"]["num_ctx"] == 4096
    assert seen["stream"] is True and seen["model"] == "gemma4:e4b"


def test_retries_without_think_for_models_that_reject_it():
    calls = []

    def chat(request):
        body = json.loads(request.content)
        calls.append(body)
        if "think" in body:
            return httpx.Response(400, json={"error": "model does not support thinking"})
        return httpx.Response(200, content=_lines("Hello"))

    client = OllamaClient(Settings(llm_model="old:1b", llm_fallbacks=[]), transport=_transport(["old:1b"], chat))
    assert _collect(client) == "Hello"
    assert "think" in calls[0] and "think" not in calls[1]


def test_fallback_model_is_chosen_from_what_ollama_has():
    assert resolve_llm_model("gemma4:e4b", ["gemma4:e4b", "qwen3.5:4b"], ["qwen3.5:4b", "x:1"]) == "qwen3.5:4b"
    assert resolve_llm_model("gemma4:e4b", ["qwen3.5:4b"], ["llama3:8b"]) is None
    assert resolve_llm_model("mymodel", [], ["mymodel:latest"]) == "mymodel"


def test_unreachable_and_missing_model_raise():
    def refuse(request):
        raise httpx.ConnectError("refused")

    down = OllamaClient(Settings(), transport=httpx.MockTransport(refuse))
    with pytest.raises(LLMUnavailable):
        _collect(down)
    status = asyncio.run(down.status())
    assert status["ready"] is False

    missing = OllamaClient(Settings(llm_fallbacks=[]), transport=_transport(["llama3:8b"],
                                                                            lambda r: httpx.Response(200)))
    with pytest.raises(LLMUnavailable):
        _collect(missing)


def test_warmup_loads_the_model_with_the_real_system_prompt():
    seen = {}

    def chat(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"message": {"role": "assistant", "content": "H"}, "done": True})

    client = OllamaClient(Settings(), transport=_transport(["gemma4:e4b"], chat))
    assert asyncio.run(client.warmup()) is True
    assert seen["messages"][0]["role"] == "system" and "Sehat Saathi" in seen["messages"][0]["content"]
    assert seen["options"]["num_predict"] == 1 and seen["think"] is False and seen["stream"] is False
