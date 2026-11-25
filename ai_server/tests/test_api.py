"""HTTP endpoints: request bounds, CORS, health, KB, TTS, ASR and the bundled app (synthetic data)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from ai_server.main import create_app

from .conftest import FakeASR, FakeTTSEngine, make_services, tiny_wav


def test_health_shape(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["version"] == "2.0.0"
    assert body["llm"]["model"] == "fake-llm" and body["llm"]["ready"] is True
    assert {"engine", "model", "ready"} <= set(body["asr"])
    assert body["tts"]["default"] == "local"
    assert [e["id"] for e in body["tts"]["engines"]] == ["local", "online"]
    assert body["languages"] == ["en", "hi", "kn", "ta", "te"]


@pytest.mark.parametrize("payload,status", [
    ({"message": "x" * 2001, "language": "en"}, 400),
    ({"message": "", "language": "en"}, 400),
    ({"message": "hi", "language": "fr"}, 400),
    ({"message": "hi", "language": "en", "history": [{"role": "user", "content": "a"}] * 9}, 400),
    ({"message": "hi", "language": "en", "history": [{"role": "user", "content": "a" * 2001}]}, 400),
    ({"message": "hi", "language": "en", "history": [{"role": "system", "content": "a"}]}, 400),
    ({"message": "hi", "language": "en", "voice": "robot"}, 400),
    ({"message": "hi", "language": "en", "screen": "nowhere"}, 400),
    ({"message": "hi", "language": "en", "speak": "maybe"}, 400),
])
def test_chat_bounds(client, payload, status):
    response = client.post("/api/chat", json=payload)
    assert response.status_code == status
    assert response.json()["code"] == "bad_request"


def test_chat_accepts_contract_limits(client):
    history = [{"role": "user" if i % 2 == 0 else "assistant", "content": "a" * 2000} for i in range(8)]
    response = client.post("/api/chat", json={"message": "b" * 2000, "language": "hi-IN", "history": history})
    assert response.status_code == 200


def test_chat_rejects_non_json_and_huge_bodies(client):
    assert client.post("/api/chat", content=b"not json", headers={"content-type": "application/json"}).status_code == 400
    huge = b'{"message":"' + b"a" * (70 * 1024) + b'"}'
    assert client.post("/api/chat", content=huge, headers={"content-type": "application/json"}).status_code == 413


def test_asr_endpoint(settings):
    asr = FakeASR(text="नमस्ते")
    services = make_services(settings, asr=asr)
    with TestClient(create_app(settings, services)) as client:
        response = client.post("/api/asr?language=hi", content=tiny_wav(0.5), headers={"content-type": "audio/wav"})
        assert response.status_code == 200
        body = response.json()
        assert body == {"text": "नमस्ते", "language": "hi", "no_speech": False, "duration_s": 1.5,
                        "timing_ms": {"decode": 3, "asr": 40}}
        assert asr.calls[0][1:] == ("audio/wav", "hi")
        # codec parameters are ignored
        ok = client.post("/api/asr?language=kn", content=b"x" * 100, headers={"content-type": "audio/webm;codecs=opus"})
        assert ok.status_code == 200


def test_asr_bounds(client):
    too_big = b"\0" * (10 * 1024 * 1024 + 1)
    assert client.post("/api/asr?language=en", content=too_big, headers={"content-type": "audio/wav"}).status_code == 413
    assert client.post("/api/asr?language=en", content=b"abc", headers={"content-type": "text/plain"}).status_code == 415
    assert client.post("/api/asr?language=xx", content=b"abc", headers={"content-type": "audio/wav"}).status_code == 400
    assert client.post("/api/asr?language=en", content=b"", headers={"content-type": "audio/wav"}).status_code == 400


def test_asr_decode_failure(settings):
    services = make_services(settings, asr=FakeASR(fail=True))
    with TestClient(create_app(settings, services)) as client:
        response = client.post("/api/asr?language=en", content=b"junk", headers={"content-type": "audio/webm"})
    assert response.status_code == 422
    assert response.json()["code"] == "asr_failed"


def test_voice_bounds(client):
    too_big = b"\0" * (10 * 1024 * 1024 + 10)
    response = client.post("/api/voice", data={"language": "en"}, files={"audio": ("a.webm", too_big, "audio/webm")})
    assert response.status_code == 413
    assert client.post("/api/voice", data={"language": "en"}).status_code in (400, 415)
    bad_history = client.post("/api/voice", data={"language": "en", "history": "{oops"},
                              files={"audio": ("a.webm", b"123", "audio/webm")})
    assert bad_history.status_code == 400
    bad_type = client.post("/api/voice", data={"language": "en"}, files={"audio": ("a.txt", b"123", "text/plain")})
    assert bad_type.status_code == 415


def test_tts_endpoint_local_and_online(settings):
    local = FakeTTSEngine("local", "audio/wav")
    online = FakeTTSEngine("online", "audio/mpeg")
    services = make_services(settings, local=local, online=online)
    with TestClient(create_app(settings, services)) as client:
        r1 = client.post("/api/tts", json={"text": "வணக்கம். நலமா?", "language": "ta", "voice": "local"})
        assert r1.status_code == 200 and r1.headers["content-type"] == "audio/wav" and r1.content[:4] == b"RIFF"
        r2 = client.post("/api/tts", json={"text": "Hello there", "language": "en", "voice": "online"})
        assert r2.status_code == 200 and r2.headers["content-type"] == "audio/mpeg"
        assert client.post("/api/tts", json={"text": "", "language": "en"}).status_code == 400
        assert client.post("/api/tts", json={"text": "x" * 4001, "language": "en"}).status_code == 400
    assert online.calls == [("Hello there", "en")]


def test_tts_online_failure_is_not_silently_replaced(settings):
    local = FakeTTSEngine("local")
    services = make_services(settings, local=local, online=FakeTTSEngine("online", "audio/mpeg", fail=True))
    with TestClient(create_app(settings, services)) as client:
        response = client.post("/api/tts", json={"text": "Hello", "language": "en", "voice": "online"})
    assert response.status_code == 502
    assert response.json()["code"] == "tts_failed"
    assert local.calls == []  # no silent fallback to another voice


def test_kb_list_and_get(client):
    items = client.get("/api/kb?kind=scheme&language=hi").json()["items"]
    ids = {i["id"] for i in items}
    assert "test-scheme" in ids and "minimal" in ids and "fever" not in ids
    for item in items:
        assert set(item) == {"id", "kind", "title", "summary", "jurisdiction"}
    health = client.get("/api/kb?kind=health").json()["items"]
    assert "fever" in [i["id"] for i in health] and "broken" not in [i["id"] for i in health]
    entry = client.get("/api/kb/fever?language=en").json()
    assert entry["id"] == "fever" and entry["sections"][0]["heading"] == "Home care"
    assert client.get("/api/kb/does-not-exist").status_code == 404
    assert client.get("/api/kb?kind=other").status_code == 400


def test_unknown_api_path_is_json_404(client):
    response = client.get("/api/nothing")
    assert response.status_code == 404 and response.json()["code"] == "not_found"


@pytest.mark.parametrize("origin", [
    "capacitor://localhost", "https://localhost", "http://localhost", "http://localhost:5173",
    "http://127.0.0.1:5173", "http://192.168.0.108:8790", "http://10.0.0.5", "http://172.20.1.2:3000",
])
def test_cors_allowed_origins(client, origin):
    response = client.options("/api/chat", headers={"Origin": origin, "Access-Control-Request-Method": "POST",
                                                    "Access-Control-Request-Headers": "content-type"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    get = client.get("/api/health", headers={"Origin": origin})
    assert get.headers["access-control-allow-origin"] == origin


@pytest.mark.parametrize("origin", ["https://evil.example.com", "http://172.32.0.1", "http://8.8.8.8"])
def test_cors_rejects_other_origins(client, origin):
    response = client.get("/api/health", headers={"Origin": origin})
    assert "access-control-allow-origin" not in response.headers


def test_private_network_preflight(client):
    response = client.options("/api/health", headers={
        "Origin": "https://localhost", "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Private-Network": "true"})
    assert response.headers.get("access-control-allow-private-network") == "true"


def test_serves_mobile_dist_with_spa_fallback(tmp_path, settings):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>app</title>", encoding="utf-8")
    (dist / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    settings.mobile_dist = dist
    services = make_services(settings)
    with TestClient(create_app(settings, services)) as client:
        assert "app" in client.get("/").text
        js = client.get("/assets/app.js")
        assert js.status_code == 200 and "javascript" in js.headers["content-type"]
        assert "<title>app</title>" in client.get("/schemes/deep/link").text
        assert client.get("/../secret.txt").status_code == 200  # falls back to index, never escapes dist


def test_landing_page_without_build(client):
    response = client.get("/")
    assert response.status_code == 200 and "AI server is running" in response.text


def test_asr_timeout_is_reported_not_hung(settings):
    import time as _time

    class SlowASR(FakeASR):
        def transcribe(self, audio, mime, language):
            _time.sleep(1.0)
            return super().transcribe(audio, mime, language)

    settings.asr_timeout_s = 0.2
    services = make_services(settings, asr=SlowASR())
    with TestClient(create_app(settings, services)) as client:
        response = client.post("/api/asr?language=hi", content=b"123", headers={"content-type": "audio/webm"})
        assert response.status_code == 503 and response.json()["code"] == "asr_failed"
        events = client.post("/api/voice", data={"language": "hi"},
                             files={"audio": ("a.webm", b"123", "audio/webm")}).text
    assert "asr_failed" in events and "event: transcript" not in events
