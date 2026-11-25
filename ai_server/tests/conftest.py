"""Shared fakes for the ai_server tests.

Everything here is SYNTHETIC test data: no real users, recordings or medical review.
Unit tests never load Ollama, Whisper, MMS-TTS or e5 models; tests marked `slow` may load e5.
"""

from __future__ import annotations

import io
import json
import sys
import wave
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ai_server.asr import ASRResult, AudioDecodeError  # noqa: E402
from ai_server.config import Settings  # noqa: E402
from ai_server.intents import IntentDetector  # noqa: E402
from ai_server.llm import LLMUnavailable  # noqa: E402
from ai_server.main import Services, create_app  # noqa: E402
from ai_server.rag import KnowledgeBase  # noqa: E402
from ai_server.tts import TTSError, TTSRegistry  # noqa: E402


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: loads real models (deselect with -m 'not slow')")


def tiny_wav(seconds: float = 0.05, rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(seconds * rate))
    return buf.getvalue()


class FakeLLM:
    """Streams a canned reply in small chunks and records the prompt it was given."""

    def __init__(self, reply: str = "Drink plenty of water and rest. If the fever lasts more than two days, "
                                    "please visit the PHC. Call 108 if there are danger signs.",
                 fail: bool = False, chunk: int = 7) -> None:
        self.reply = reply
        self.fail = fail
        self.chunk = chunk
        self.calls: list[list[dict]] = []
        self.model = "fake-llm"

    @property
    def ready(self) -> bool:
        return not self.fail

    async def status(self):
        return {"model": self.model, "ready": not self.fail, "reachable": not self.fail}

    async def stream_chat(self, messages, num_predict=None):
        self.calls.append(messages)
        if self.fail:
            raise LLMUnavailable("Ollama is not reachable.")
        for i in range(0, len(self.reply), self.chunk):
            yield self.reply[i:i + self.chunk]

    async def warmup(self):
        return True


class FakeTTSEngine:
    def __init__(self, engine_id: str = "local", mime: str = "audio/wav", fail: bool = False) -> None:
        self.id = engine_id
        self.label = "Fake " + engine_id
        self.languages = ["en", "hi", "kn", "ta", "te"]
        self.mime = mime
        self.fail = fail
        self.calls: list[tuple[str, str]] = []

    @property
    def ready(self) -> bool:
        return True

    def synthesize(self, text: str, language: str):
        self.calls.append((text, language))
        if self.fail:
            raise TTSError("fake failure")
        return (tiny_wav() if self.mime == "audio/wav" else b"ID3fake-mp3"), self.mime


class FakeASR:
    name = "fake-asr"
    model_name = "fake"

    def __init__(self, text: str = "I have fever since yesterday", fail: bool = False) -> None:
        self.text = text
        self.fail = fail
        self.calls: list[tuple[int, str, str]] = []

    @property
    def ready(self) -> bool:
        return True

    def describe(self):
        return {"engine": self.name, "model": self.model_name, "ready": True}

    def transcribe(self, audio: bytes, mime: str, language: str) -> ASRResult:
        self.calls.append((len(audio), mime, language))
        if self.fail:
            raise AudioDecodeError("cannot decode")
        return ASRResult(self.text, language, not bool(self.text), 1.5, {"decode": 3, "asr": 40})


SYNTHETIC_KB = {
    "health/fever.json": {
        "id": "fever", "kind": "health", "title": "Fever (synthetic test entry)", "jurisdiction": "India",
        "summary": "Synthetic test text: fever is a raised body temperature, often from infection.",
        "sections": [{"heading": "Home care", "text": "Synthetic: rest, fluids, and paracetamol as per the label.",
                      "source_ids": ["s1"]}],
        "red_flags": ["fever with stiff neck"],
        "keywords": {"en": ["fever", "temperature"], "hi": ["बुखार", "bukhar"], "kn": ["ಜ್ವರ"], "ta": ["காய்ச்சல்"],
                     "te": ["జ్వరం"]},
        "sources": [{"id": "s1", "title": "Synthetic source", "publisher": "Test", "url": "https://example.org/fever"}],
    },
    "schemes/test-scheme.json": {
        "id": "test-scheme", "kind": "scheme", "title": "Synthetic Health Cover Scheme", "jurisdiction": "India",
        "summary": "Synthetic test scheme: free hospital treatment cover for eligible families.",
        "sections": [{"heading": "How to apply", "text": "Synthetic: visit the CSC with your ID.", "source_ids": ["s2"]}],
        "keywords": {"en": ["synthcover", "health cover"], "hi": ["सिंथकवर"]},
        "sources": [{"id": "s2", "title": "Synthetic scheme portal", "publisher": "Test", "url": "https://example.org/s"}],
    },
    "schemes/minimal.json": {"title": "Minimal synthetic entry with missing fields"},
}


@pytest.fixture()
def kb_dir(tmp_path: Path) -> Path:
    root = tmp_path / "kb"
    for rel, data in SYNTHETIC_KB.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    (root / "health" / "broken.json").write_text("{not json", encoding="utf-8")
    # synthetic filler topics so BM25 IDF behaves like a real-sized corpus
    for i, topic in enumerate(["eye care", "tooth ache", "skin rash", "ear pain", "knee joint", "hair loss",
                               "sleep problems", "back strain", "foot corns", "hiccups", "nose bleed", "sunburn"]):
        filler = {"id": f"filler-{i}", "kind": "health", "title": f"Synthetic {topic}",
                  "summary": f"Synthetic filler entry about {topic} for retrieval tests.",
                  "sections": [{"heading": "Notes", "text": f"Synthetic advice about {topic}."}],
                  "keywords": {"en": [topic]}}
        (root / "health" / f"filler-{i}.json").write_text(json.dumps(filler), encoding="utf-8")
    return root


@pytest.fixture()
def settings(tmp_path: Path, kb_dir: Path) -> Settings:
    return Settings(kb_dir=kb_dir, cache_dir=tmp_path / "cache", mobile_dist=tmp_path / "no-dist", warmup=False)


def make_services(settings: Settings, *, llm=None, asr=None, local=None, online=None) -> Services:
    registry = TTSRegistry(default="local")
    registry.register(local or FakeTTSEngine("local", "audio/wav"))
    registry.register(online or FakeTTSEngine("online", "audio/mpeg"))
    exemplars = ROOT / "ai_server" / "data" / "intent_exemplars.json"
    return Services(
        settings,
        llm=llm or FakeLLM(),
        kb=KnowledgeBase(settings.kb_dir, embedder=None, cache_dir=settings.cache_dir),
        intents=IntentDetector(exemplars, embedder=None),
        tts=registry,
        asr=asr or FakeASR(),
    )


@pytest.fixture()
def services(settings: Settings) -> Services:
    return make_services(settings)


@pytest.fixture()
def client(settings: Settings, services: Services):
    from fastapi.testclient import TestClient

    app = create_app(settings, services)
    with TestClient(app) as test_client:
        yield test_client


def parse_sse(body: str) -> list[tuple[str, dict]]:
    events: list[tuple[str, dict]] = []
    for block in body.replace("\r\n", "\n").split("\n\n"):
        lines = [line for line in block.split("\n") if line and not line.startswith(":")]
        if not lines:
            continue
        name = next((line[6:].strip() for line in lines if line.startswith("event:")), "message")
        data = "\n".join(line[5:].lstrip() for line in lines if line.startswith("data:"))
        events.append((name, json.loads(data)))
    return events
