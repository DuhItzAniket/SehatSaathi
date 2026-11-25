"""SSE event order and JSON shape for /api/chat and /api/voice (synthetic data, mocked models)."""

from __future__ import annotations

import base64
import json

from fastapi.testclient import TestClient

from ai_server.main import create_app

from .conftest import FakeASR, FakeLLM, FakeTTSEngine, make_services, parse_sse, tiny_wav

ORDER = ["transcript", "intent", "token", "sentence", "sources", "actions", "done", "error"]


def _chat(client, **body):
    payload = {"message": "I have fever, what should I do?", "language": "en", "history": [], "speak": False,
               "voice": "local", "screen": "chat"}
    payload.update(body)
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    return parse_sse(response.text)


def _assert_order(events):
    names = [name for name, _ in events]
    assert names[-1] in ("done", "error")
    assert names.count("done") + names.count("error") == 1
    # token/sentence interleave; everything else is in contract order
    collapsed = []
    for name in names:
        key = "body" if name in ("token", "sentence") else name
        if not collapsed or collapsed[-1] != key:
            collapsed.append(key)
    expected = [n for n in ["transcript", "intent", "body", "sources", "actions", "done", "error"] if n in collapsed]
    assert collapsed == expected, names


def test_chat_without_speech_event_order_and_shape(client):
    events = _chat(client)
    _assert_order(events)
    names = [n for n, _ in events]
    assert names[0] == "intent"
    assert "sentence" not in names
    intent = events[0][1]
    assert intent == {"intent": "chat", "action": None, "confidence": intent["confidence"]}
    assert 0.0 <= intent["confidence"] <= 1.0
    tokens = "".join(d["text"] for n, d in events if n == "token")
    done = events[-1][1]
    assert done["reply"] == tokens.strip()
    assert done["emergency"] is False
    for key in ("asr", "retrieval", "llm_first_token", "tts_first_audio", "total"):
        assert isinstance(done["timing_ms"][key], int)
    sources = next(d for n, d in events if n == "sources")
    assert isinstance(sources["items"], list)
    for item in sources["items"]:
        assert set(item) >= {"id", "title", "publisher", "url"}
    actions = next(d for n, d in events if n == "actions")
    for item in actions["items"]:
        assert "type" in item and "label" in item


def test_chat_grounds_on_knowledge_and_suggests_actions(client):
    events = _chat(client, message="fever home care")
    sources = next(d for n, d in events if n == "sources")["items"]
    assert any(s["id"] == "fever" for s in sources)
    actions = next(d for n, d in events if n == "actions")["items"]
    assert {"type": "open_kb", "id": "fever"} in [{k: v for k, v in a.items() if k != "label"} for a in actions]
    # the reply mentions the PHC -> a "find hospital" chip
    assert any(a["type"] == "open_maps" and a["query"] == "hospital near me" for a in actions)


def test_chat_with_speech_sentences_are_ordered_and_base64(client):
    events = _chat(client, speak=True)
    _assert_order(events)
    sentences = [d for n, d in events if n == "sentence"]
    assert len(sentences) >= 2
    assert [s["index"] for s in sentences] == list(range(len(sentences)))
    for s in sentences:
        assert s["mime"] == "audio/wav"
        assert base64.b64decode(s["audio"])[:4] == b"RIFF"
        assert s["text"].strip()
    assert events[-1][1]["timing_ms"]["tts_first_audio"] > 0


def test_online_voice_returns_mpeg(client):
    events = _chat(client, speak=True, voice="online")
    sentences = [d for n, d in events if n == "sentence"]
    assert sentences and all(s["mime"] == "audio/mpeg" for s in sentences)


def test_navigation_command_skips_llm(settings):
    llm = FakeLLM()
    services = make_services(settings, llm=llm)
    with TestClient(create_app(settings, services)) as client:
        events = _chat(client, message="yojana dikhao", language="hi", speak=True)
    _assert_order(events)
    intent = events[0][1]
    assert intent["intent"] == "navigate"
    assert intent["action"] == {"type": "navigate", "screen": "schemes"}
    tokens = "".join(d["text"] for n, d in events if n == "token")
    assert "योजना" in tokens
    assert [n for n, _ in events].count("sentence") == 1
    assert llm.calls == []


def test_call_command(client):
    events = _chat(client, message="108 ko call karo", language="hi")
    assert events[0][1]["action"] == {"type": "call", "number": "108"}
    assert events[-1][0] == "done"


def test_stop_command_is_silent(client):
    events = _chat(client, message="stop", speak=True)
    assert events[0][1]["intent"] == "stop"
    assert "sentence" not in [n for n, _ in events]
    assert events[-1][1]["reply"] == ""


def test_emergency_puts_urgent_advice_first(client):
    events = _chat(client, message="my father has chest pain and is sweating", speak=True)
    tokens = [d["text"] for n, d in events if n == "token"]
    assert tokens[0].startswith("This sounds like an emergency")
    first_sentence = next(d for n, d in events if n == "sentence")
    assert "108" in first_sentence["text"]
    actions = next(d for n, d in events if n == "actions")["items"]
    assert {"type": "call", "number": "108"} in [{k: v for k, v in a.items() if k != "label"} for a in actions]
    assert events[-1][1]["emergency"] is True


def test_llm_unavailable_gives_error_event(settings):
    services = make_services(settings, llm=FakeLLM(fail=True))
    with TestClient(create_app(settings, services)) as client:
        events = _chat(client)
    assert events[0][0] == "intent"
    assert events[-1][0] == "error"
    assert events[-1][1]["code"] == "llm_unavailable"
    assert events[-1][1]["message"]


def test_llm_unavailable_still_answers_emergency_prefix(settings):
    services = make_services(settings, llm=FakeLLM(fail=True))
    with TestClient(create_app(settings, services)) as client:
        events = _chat(client, message="snake bite on my leg")
    assert events[-1][0] == "done"
    assert events[-1][1]["emergency"] is True
    assert "108" in events[-1][1]["reply"]


def test_tts_failure_does_not_end_the_answer(settings):
    services = make_services(settings, local=FakeTTSEngine("local", fail=True))
    with TestClient(create_app(settings, services)) as client:
        events = _chat(client, speak=True)
    assert events[-1][0] == "done"
    sentences = [d for n, d in events if n == "sentence"]
    assert sentences and all(s["audio"] == "" and s.get("error") == "tts_failed" for s in sentences)


def test_prompt_has_language_rule_history_and_context(settings):
    llm = FakeLLM(reply="ಜ್ವರ ಇದ್ದರೆ ವಿಶ್ರಾಂತಿ ಮಾಡಿ ಮತ್ತು ನೀರು ಕುಡಿಯಿರಿ.")
    services = make_services(settings, llm=llm)
    history = [{"role": "user", "content": "hello"}, {"role": "assistant", "content": "Namaste"}]
    with TestClient(create_app(settings, services)) as client:
        _chat(client, message="ನನಗೆ ಜ್ವರ ಇದೆ", language="kn", history=history)
    messages = llm.calls[0]
    assert messages[0]["role"] == "system"
    assert "Kannada" in messages[0]["content"] and "Kannada script" in messages[0]["content"]
    assert "Never refuse" in messages[0]["content"]
    assert "[1]" in messages[0]["content"]  # numbered knowledge notes
    assert messages[1] == {"role": "user", "content": "hello"}
    assert messages[2] == {"role": "assistant", "content": "Namaste"}
    assert messages[-1]["content"].startswith("ನನಗೆ ಜ್ವರ ಇದೆ")


def _voice(client, *, audio=None, mime="audio/webm", **fields):
    form = {"language": "en", "history": "[]", "speak": "false", "voice": "local", "screen": "chat"}
    form.update(fields)
    files = {"audio": ("speech.webm", audio if audio is not None else tiny_wav(0.5), mime)}
    return client.post("/api/voice", data=form, files=files)


def test_voice_transcript_comes_first(settings):
    asr = FakeASR(text="I have fever since yesterday")
    services = make_services(settings, asr=asr)
    with TestClient(create_app(settings, services)) as client:
        response = _voice(client, speak="true", language="en")
    assert response.status_code == 200
    events = parse_sse(response.text)
    _assert_order(events)
    assert events[0] == ("transcript", {"text": "I have fever since yesterday", "language": "en",
                                        "selected_language": "en", "no_speech": False})
    assert events[1][0] == "intent"
    assert [n for n, _ in events].count("sentence") >= 1
    done = events[-1][1]
    assert done["timing_ms"]["asr"] == 43
    assert asr.calls and asr.calls[0][1] == "audio/webm" and asr.calls[0][2] == "en"


def test_voice_no_speech_finishes_immediately(settings):
    services = make_services(settings, asr=FakeASR(text=""))
    with TestClient(create_app(settings, services)) as client:
        events = parse_sse(_voice(client).text)
    assert [n for n, _ in events] == ["transcript", "done"]
    assert events[0][1]["no_speech"] is True
    assert events[1][1]["reply"] == ""


def test_voice_asr_failure_is_terminal_error(settings):
    services = make_services(settings, asr=FakeASR(fail=True))
    with TestClient(create_app(settings, services)) as client:
        events = parse_sse(_voice(client).text)
    assert events == [("error", {"code": "asr_failed", "message": events[0][1]["message"]})]


def test_voice_command_in_tamil(settings):
    services = make_services(settings, asr=FakeASR(text="திட்டங்களைக் காட்டு"))
    with TestClient(create_app(settings, services)) as client:
        events = parse_sse(_voice(client, language="ta", speak="true").text)
    assert events[0][0] == "transcript"
    assert events[1][1]["action"] == {"type": "navigate", "screen": "schemes"}
    sentence = next(d for n, d in events if n == "sentence")
    assert "திட்ட" in sentence["text"]


def test_sse_frames_are_valid_utf8_json(client):
    response = client.post("/api/chat", json={"message": "बुखार में क्या करें", "language": "hi"})
    raw = response.content.decode("utf-8")
    for block in raw.split("\n\n"):
        for line in block.split("\n"):
            if line.startswith("data:"):
                json.loads(line[5:])
            else:
                assert line == "" or line.startswith("event:") or line.startswith(":")


def test_empty_llm_answer_is_an_error_not_a_blank_reply(settings):
    services = make_services(settings, llm=FakeLLM(reply=""))  # e.g. the model only produced hidden thinking
    with TestClient(create_app(settings, services)) as client:
        events = _chat(client, speak=True)
    assert events[-1][0] == "error"
    assert events[-1][1]["code"] == "llm_unavailable"
    assert events[-1][1]["message"]


def test_empty_llm_answer_after_emergency_prefix_still_finishes(settings):
    services = make_services(settings, llm=FakeLLM(reply="   "))
    with TestClient(create_app(settings, services)) as client:
        events = _chat(client, message="snake bite on my leg", speak=True)
    assert events[-1][0] == "done"
    assert events[-1][1]["emergency"] is True
    assert "108" in events[-1][1]["reply"]
    assert events[-1][1]["warning"] == "llm_unavailable"


def test_stray_hindi_word_in_kannada_answer_is_rewritten(settings):
    llm = FakeLLM(reply="ನೀರು ನಿಲ್ಲುವ ಪಾತ್ರೆಗಳನ್ನು ಖಾಲಿ ಮಾಡಿ. कूलर ನೀರನ್ನು ವಾರಕ್ಕೊಮ್ಮೆ ಬದಲಾಯಿಸಿ.", chunk=3)
    services = make_services(settings, llm=llm)
    with TestClient(create_app(settings, services)) as client:
        events = _chat(client, message="ಡೆಂಗ್ಯೂ ತಡೆಯುವುದು ಹೇಗೆ", language="kn", speak=True)
    done = events[-1][1]
    assert events[-1][0] == "done"
    assert "ಕೂಲರ" in done["reply"]
    for name, data in events:
        if name in ("token", "sentence"):
            assert not any("ऀ" <= c <= "ॿ" for c in data["text"]), data["text"]


# ---- hands-free wake word (synthetic transcripts)

def test_wake_mode_ignores_speech_not_addressed_to_the_assistant(settings):
    asr = FakeASR(text="my neighbour said the bus is late")
    services = make_services(settings, asr=asr)
    with TestClient(create_app(settings, services)) as client:
        response = _voice(client, wake="true", speak="true")
    events = parse_sse(response.text)
    assert [name for name, _ in events] == ["transcript", "done"]
    assert events[0][1]["wake"] is False and events[0][1]["text"] == ""
    assert events[1][1]["wake"] is False and events[1][1]["reply"] == ""


def test_wake_word_alone_prompts_for_the_question(settings):
    asr = FakeASR(text="Hey Sesha")
    services = make_services(settings, asr=asr)
    with TestClient(create_app(settings, services)) as client:
        response = _voice(client, wake="true", speak="true")
    events = parse_sse(response.text)
    names = [name for name, _ in events]
    assert names[0] == "transcript" and events[0][1]["wake"] is True and events[0][1]["text"] == ""
    assert ("intent", {"intent": "wake", "action": None, "confidence": 1.0}) in events
    assert "sentence" in names
    assert events[-1][0] == "done" and events[-1][1]["awaiting_question"] is True


def test_wake_word_with_question_answers_the_question(settings):
    asr = FakeASR(text="Sesha, I have fever since yesterday")
    services = make_services(settings, asr=asr)
    with TestClient(create_app(settings, services)) as client:
        response = _voice(client, wake="true", speak="false")
    events = parse_sse(response.text)
    assert events[0][0] == "transcript"
    assert events[0][1]["wake"] is True and events[0][1]["text"] == "I have fever since yesterday"
    assert events[1][0] == "intent" and events[-1][0] == "done"
    assert events[-1][1]["reply"]
