"""One conversational turn: intent -> (command reply) or (safety -> retrieval -> LLM -> speech).

Events are yielded as (name, data) tuples in the order fixed by docs/ai/API_CONTRACT.md:
intent, token*, sentence* (interleaved with tokens), sources, actions, done | error.
Speech for each finished sentence is synthesised in a thread pool while the LLM keeps
generating, and sentence events are released strictly in index order.
"""

from __future__ import annotations

import asyncio
import base64
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, AsyncIterator

from . import safety as safety_mod
from .config import LANGUAGES, Settings
from .intents import SPOKEN_COMMANDS, IntentDetector, IntentResult
from .langid import detect_text_language
from .llm import LLMUnavailable, OllamaClient
from .prompts import build_messages
from .rag import KnowledgeBase, Retrieved
from .text import SentenceStreamer, clean_for_speech, clean_token, fix_script, plain
from .translate import TranslationError
from .tts import TTSError, TTSRegistry

log = logging.getLogger("sehat.pipeline")

Event = tuple[str, dict]

# Red-flag categories -> KB entries that should always be in context when present.
CATEGORY_KB_HINTS = {
    "snakebite": ["snakebite-first-aid"],
    "chest_pain": ["heart-attack-stroke-signs"],
    "stroke": ["heart-attack-stroke-signs"],
    "self_harm": ["mental-health-tele-manas", "tele-manas"],
    "poisoning": ["pesticide-poison-swallowing"],
    "burns_shock": ["burns-first-aid"],
    "bleeding": ["cuts-and-heavy-bleeding"],
    "pregnancy": ["pregnancy-care"],
    "injury": ["fractures-sprains-first-aid"],
    "unconscious": ["emergency-numbers-india"],
    "breathing": ["emergency-numbers-india"],
    "seizure": ["emergency-numbers-india"],
}

CARE_WORDS = [
    "doctor", "hospital", "phc", "clinic", "health centre", "health center", "डॉक्टर", "अस्पताल", "स्वास्थ्य केंद्र",
    "ಆಸ್ಪತ್ರೆ", "ವೈದ್ಯ", "ಡಾಕ್ಟರ್", "ಆರೋಗ್ಯ ಕೇಂದ್ರ", "மருத்துவ", "டாக்டர்", "சுகாதார நிலைய", "ஆஸ்பத்திரி",
    "ఆసుపత్రి", "డాక్టర్", "వైద్య", "ఆరోగ్య కేంద్ర", "aspatal", "daktar",
]
MAPS_LABEL = {"en": "Find a hospital nearby", "hi": "नज़दीकी अस्पताल खोजें", "kn": "ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆ ಹುಡುಕಿ",
              "ta": "அருகிலுள்ள மருத்துவமனையைத் தேடுங்கள்", "te": "దగ్గరలోని ఆసుపత్రిని వెతకండి"}
KB_LABEL = {"en": "Read more", "hi": "पूरी जानकारी पढ़ें", "kn": "ಪೂರ್ಣ ಮಾಹಿತಿ ಓದಿ", "ta": "முழு விவரம் படிக்கவும்",
            "te": "పూర్తి సమాచారం చదవండి"}
FALLBACK_REPLY = {
    "en": "Sorry, I could not answer just now. Please try again.",
    "hi": "माफ़ कीजिए, अभी जवाब नहीं दे पाई। कृपया फिर से कोशिश कीजिए।",
    "kn": "ಕ್ಷಮಿಸಿ, ಈಗ ಉತ್ತರಿಸಲು ಆಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
    "ta": "மன்னிக்கவும், இப்போது பதில் சொல்ல முடியவில்லை. மீண்டும் முயற்சி செய்யுங்கள்.",
    "te": "క్షమించండి, ఇప్పుడు జవాబు ఇవ్వలేకపోయాను. దయచేసి మళ్ళీ ప్రయత్నించండి.",
}


@dataclass
class TurnRequest:
    message: str
    language: str = "en"
    history: list[dict[str, str]] = field(default_factory=list)
    speak: bool = False
    voice: str = "local"
    screen: str = "chat"
    # Reply in the language the question was asked in, even if another one is selected.
    auto_language: bool = True


class TurnError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _ms(start: float) -> int:
    return int((time.perf_counter() - start) * 1000)


class Pipeline:
    def __init__(
        self,
        settings: Settings,
        llm: OllamaClient,
        kb: KnowledgeBase | None,
        intents: IntentDetector,
        tts: TTSRegistry,
        translator: Any | None = None,
        tts_workers: int = 3,
        cpu_workers: int = 2,
        red_flags: safety_mod.SemanticRedFlags | None = None,
    ) -> None:
        self.settings = settings
        self.llm = llm
        self.kb = kb
        self.intents = intents
        self.tts = tts
        self.translator = translator
        self.tts_pool = ThreadPoolExecutor(max_workers=tts_workers, thread_name_prefix="sehat-tts")
        self.cpu_pool = ThreadPoolExecutor(max_workers=cpu_workers, thread_name_prefix="sehat-cpu")
        self._kb_version_for_intents = -1
        if red_flags is None and getattr(settings, "red_flag_semantic", False):
            # semantic red-flag stage shares the intent detector's e5 embedder (inert without one)
            red_flags = safety_mod.SemanticRedFlags(
                getattr(settings, "red_flag_exemplars_path", safety_mod.EXEMPLARS_PATH),
                embedder=getattr(intents, "embedder", None),
                cache_dir=settings.cache_dir,
                threshold=settings.red_flag_threshold,
                margin=settings.red_flag_margin,
            )
        self.red_flags = red_flags

    # ------------------------------------------------------------ helpers
    def _sync_scheme_names(self) -> None:
        if self.kb is None:
            return
        if self.kb.version != self._kb_version_for_intents:
            self.intents.extra_scheme_names = [n for n in self.kb.scheme_names() if len(n) >= 4]
            self._kb_version_for_intents = self.kb.version

    def _detect(self, message: str, language: str) -> IntentResult:
        try:
            if self.kb is not None:
                self.kb.refresh(embed=False)
            self._sync_scheme_names()
        except Exception:  # noqa: BLE001
            pass
        return self.intents.detect(message, language)

    def _safety(self, message: str, language: str) -> safety_mod.SafetyResult:
        try:
            return safety_mod.check(message, language, semantic=self.red_flags)
        except Exception:  # noqa: BLE001 - the semantic stage must never cost the lexicon result
            log.warning("semantic red-flag check failed; using the lexicon only")
            return safety_mod.check(message, language)

    def _retrieve(self, query: str, language: str, categories: list[str]) -> list[Retrieved]:
        if self.kb is None:
            return []
        results = self.kb.retrieve(query, language, k=max(self.settings.rag_top_k + 2, 6))
        relevant = [r for r in results if r.relevant]
        selected: list[Retrieved] = []
        if relevant:
            top = relevant[0]
            for r in relevant:
                if r.entry_id == top.entry_id or r.dense >= top.dense - 0.035:
                    selected.append(r)
        # always ground emergencies in the matching first-aid entry when the KB has one
        hinted: list[Retrieved] = []
        have = {r.entry_id for r in selected}
        for category in categories:
            for entry_id in CATEGORY_KB_HINTS.get(category, []):
                if entry_id in have or entry_id not in self.kb.entries:
                    continue
                for passage in self._entry_passages(entry_id):
                    hinted.append(Retrieved(passage=passage, score=1.0, dense=1.0, bm25=0.0, relevant=True))
                have.add(entry_id)
                break
        return (hinted + selected)[: self.settings.rag_top_k]

    def _entry_passages(self, entry_id: str, limit: int = 2):
        passages = [p for p in self.kb.passages if p.entry_id == entry_id] if self.kb else []
        preferred = [p for p in passages if p.heading == "Summary"]
        preferred += [p for p in passages if any(w in p.heading.lower() for w in ("home", "do", "first aid", "help"))
                      and p not in preferred]
        preferred += [p for p in passages if p not in preferred]
        return preferred[:limit]

    def _synth(self, text: str, language: str, voice: str) -> tuple[str, str]:
        audio, mime = self.tts.synthesize(text, language, voice)
        return base64.b64encode(audio).decode("ascii"), mime

    def _sources(self, passages: list[Retrieved]) -> list[dict]:
        items: list[dict] = []
        seen: set[str] = set()
        for r in passages:
            if r.entry_id in seen or self.kb is None:
                continue
            seen.add(r.entry_id)
            items.append(self.kb.source_for(r.entry_id, r.passage.source_ids))
        return items

    def _actions(self, req: TurnRequest, safety: safety_mod.SafetyResult, passages: list[Retrieved],
                 reply: str) -> list[dict]:
        actions: list[dict] = list(safety.actions)
        lang = req.language
        text = plain(f"{req.message} {reply}")
        mentions_care = any((w in text) if not w.isascii() else (f" {w} " in f" {text} ") for w in CARE_WORDS)
        if safety.emergency or mentions_care:
            actions.append({"type": "open_maps", "query": "hospital near me", "label": MAPS_LABEL.get(lang, MAPS_LABEL["en"])})
        if passages and self.kb is not None:
            top = passages[0]
            entry = self.kb.entries.get(top.entry_id) or {}
            title = entry.get("title") or top.entry_id
            label = KB_LABEL.get(lang, KB_LABEL["en"])
            actions.append({"type": "open_kb", "id": top.entry_id, "label": f"{label}: {title}" if lang == "en" else label})
        unique: list[dict] = []
        seen: set[tuple] = set()
        for action in actions:
            key = tuple(sorted((k, str(v)) for k, v in action.items() if k != "label"))
            if key not in seen:
                seen.add(key)
                unique.append(action)
        return unique[:4]

    # ------------------------------------------------------------ main entry
    async def run(self, req: TurnRequest, timing: dict[str, int] | None = None,
                  started: float | None = None) -> AsyncIterator[Event]:
        started = started or time.perf_counter()
        timing = dict(timing or {})
        timing.setdefault("asr", 0)
        loop = asyncio.get_running_loop()
        language = req.language if req.language in LANGUAGES else "en"
        if req.auto_language and req.message:
            detected, reason = detect_text_language(req.message, language)
            if detected in LANGUAGES and detected != language:
                log.info("reply language %s -> %s (%s)", language, detected, reason)
                language = detected
        req.language = language
        voice = req.voice if req.voice in self.tts.ids() else self.tts.default

        t = time.perf_counter()
        intent = await loop.run_in_executor(self.cpu_pool, self._detect, req.message, language)
        timing["intent"] = _ms(t)
        t = time.perf_counter()
        safety = await loop.run_in_executor(self.cpu_pool, self._safety, req.message, language)
        timing["safety"] = _ms(t)
        if safety.emergency:
            log.info("red flag source=%s categories=%s", safety.source, ",".join(safety.categories))
        yield "intent", intent.event()

        if intent.is_command:
            async for event in self._command(req, intent, safety, voice, timing, started):
                yield event
            return
        async for event in self._chat(req, language, safety, voice, timing, started):
            yield event

    async def _command(self, req: TurnRequest, intent: IntentResult, safety: safety_mod.SafetyResult,
                       voice: str, timing: dict[str, int], started: float) -> AsyncIterator[Event]:
        loop = asyncio.get_running_loop()
        text = intent.confirmation_text
        timing.update({"retrieval": 0, "llm_first_token": 0, "tts_first_audio": 0})
        if text:
            yield "token", {"text": text}
        if text and req.speak and intent.intent in SPOKEN_COMMANDS:
            try:
                audio, mime = await loop.run_in_executor(self.tts_pool, self._synth, text, intent.reply_language, voice)
                payload = {"index": 0, "text": text, "audio": audio, "mime": mime}
            except TTSError:
                payload = {"index": 0, "text": text, "audio": "", "mime": "", "error": "tts_failed"}
            timing["tts_first_audio"] = _ms(started)
            yield "sentence", payload
        yield "sources", {"items": []}
        yield "actions", {"items": list(safety.actions) if safety.emergency else []}
        timing["total"] = _ms(started)
        log.info("turn command=%s timing=%s", intent.intent, timing)
        yield "done", {"reply": text, "emergency": bool(safety.emergency), "timing_ms": timing,
                       "language": intent.reply_language or req.language}

    async def _chat(self, req: TurnRequest, language: str, safety: safety_mod.SafetyResult, voice: str,
                    timing: dict[str, int], started: float) -> AsyncIterator[Event]:
        loop = asyncio.get_running_loop()
        pivot = language in self.settings.pivot_langs and self.translator is not None
        out: asyncio.Queue = asyncio.Queue()
        tts_queue: asyncio.Queue = asyncio.Queue()
        done_marker = object()
        state: dict[str, Any] = {"index": 0, "reply": [], "error": None, "passages": []}
        timing.update({"retrieval": 0, "llm_first_token": 0, "tts_first_audio": 0})

        def schedule(sentence: str, lang: str) -> None:
            sentence = sentence.strip()
            if not sentence or not req.speak:
                return
            if not clean_for_speech(sentence):
                return
            idx = state["index"]
            state["index"] += 1
            future = loop.run_in_executor(self.tts_pool, self._synth, sentence, lang, voice)
            tts_queue.put_nowait((idx, sentence, future))

        async def emit_text(text: str) -> None:
            if text:
                state["reply"].append(text)
                await out.put(("token", {"text": text}))

        async def producer() -> None:
            try:
                if safety.prefix:
                    await emit_text(safety.prefix + " ")
                    schedule(safety.prefix, language)
                query = req.message
                if pivot:
                    t = time.perf_counter()
                    query = await loop.run_in_executor(self.cpu_pool, self.translator.translate, req.message,
                                                       language, "en")
                    timing["translate_in"] = _ms(t)
                retrieval_query = query
                if len(query.split()) < 5:
                    last_user = next((h.get("content", "") for h in reversed(req.history)
                                      if h.get("role") == "user"), "")
                    if last_user:
                        retrieval_query = f"{last_user[:300]} {query}"
                t = time.perf_counter()
                try:
                    passages = await loop.run_in_executor(self.cpu_pool, self._retrieve, retrieval_query, language,
                                                          safety.categories)
                except Exception:  # noqa: BLE001 - answer without grounding rather than fail
                    log.warning("retrieval failed; answering without knowledge notes")
                    passages = []
                timing["retrieval"] = _ms(t)
                state["passages"] = passages
                gen_language = "en" if pivot else language
                messages = build_messages(
                    query, gen_language, req.history, passages, emergency=safety.emergency,
                    mental_health=safety.mental_health, screen=req.screen,
                )
                streamer = SentenceStreamer()
                first = True
                async for chunk in self.llm.stream_chat(messages, num_predict=self.settings.num_predict_for(gen_language)):
                    if first:
                        timing["llm_first_token"] = _ms(started)
                        first = False
                    if pivot:
                        for sentence in streamer.feed(chunk):
                            await self._emit_translated(sentence, language, emit_text, schedule)
                    else:
                        cleaned = fix_script(clean_token(chunk), language)
                        if not state["reply"]:
                            cleaned = cleaned.lstrip()
                        await emit_text(cleaned)
                        for sentence in streamer.feed(cleaned):
                            schedule(sentence, language)
                for sentence in streamer.flush():
                    if pivot:
                        await self._emit_translated(sentence, language, emit_text, schedule)
                    else:
                        schedule(sentence, language)
            except LLMUnavailable as exc:
                state["error"] = ("llm_unavailable", str(exc))
            except TranslationError as exc:
                state["error"] = ("llm_unavailable", f"translation failed: {exc}")
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - log the type only: messages may hold user text
                log.error("turn failed: %s", type(exc).__name__)
                state["error"] = ("llm_unavailable", "The answer could not be generated.")
            finally:
                await tts_queue.put(None)

        async def sentence_emitter() -> None:
            try:
                while True:
                    item = await tts_queue.get()
                    if item is None:
                        break
                    idx, sentence, future = item
                    try:
                        audio, mime = await future
                        payload = {"index": idx, "text": sentence, "audio": audio, "mime": mime}
                    except Exception:  # noqa: BLE001 - one failed sentence must not end the answer
                        payload = {"index": idx, "text": sentence, "audio": "", "mime": "", "error": "tts_failed"}
                    if not timing.get("tts_first_audio"):
                        timing["tts_first_audio"] = _ms(started)
                    await out.put(("sentence", payload))
            finally:
                await out.put(done_marker)

        tasks = [asyncio.create_task(producer()), asyncio.create_task(sentence_emitter())]
        try:
            while True:
                item = await out.get()
                if item is done_marker:
                    break
                yield item
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()

        reply = "".join(state["reply"]).strip()
        llm_text = reply[len(safety.prefix):].strip() if safety.prefix else reply
        if not llm_text and not state["error"]:
            # the model finished without any visible text (e.g. it only "thought"): never send an empty answer
            state["error"] = ("llm_unavailable", "The model returned an empty answer.")
        if state["error"] and not llm_text:
            if not safety.prefix:
                code, detail = state["error"]
                timing["total"] = _ms(started)
                log.info("turn failed code=%s timing=%s", code, timing)
                yield "error", {"code": code, "message": FALLBACK_REPLY.get(language, FALLBACK_REPLY["en"]),
                                "detail": detail}
                return
        passages = state["passages"]
        yield "sources", {"items": self._sources(passages)}
        yield "actions", {"items": self._actions(req, safety, passages, reply)}
        timing["total"] = _ms(started)
        done: dict[str, Any] = {"reply": reply, "emergency": bool(safety.emergency), "timing_ms": timing,
                                "language": language}
        if state["error"]:
            done["warning"] = state["error"][0]
        log.info("turn chat lang=%s emergency=%s sentences=%d chars=%d timing=%s", language, safety.emergency,
                 state["index"], len(reply), timing)
        yield "done", done

    async def _emit_translated(self, sentence: str, language: str, emit_text, schedule) -> None:
        loop = asyncio.get_running_loop()
        translated = await loop.run_in_executor(self.cpu_pool, self.translator.translate, sentence, "en", language)
        await emit_text(translated.strip() + " ")
        schedule(translated, language)

    def shutdown(self) -> None:
        self.tts_pool.shutdown(wait=False, cancel_futures=True)
        self.cpu_pool.shutdown(wait=False, cancel_futures=True)
