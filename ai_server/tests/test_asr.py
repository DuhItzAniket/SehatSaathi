"""ASR plumbing without loading Whisper or IndicConformer: decoding, routing, GPU deadline rescue."""

from __future__ import annotations

import glob
import os
import shutil
import tempfile
import time
from types import SimpleNamespace

import numpy as np
import pytest

from ai_server import asr as asr_mod
from ai_server.asr import ASRResult, ASRRouter, FasterWhisperEngine

from .conftest import tiny_wav


class FakeWhisperModel:
    def __init__(self, text: str, delay: float = 0.0) -> None:
        self.text = text
        self.delay = delay
        self.calls = 0

    def transcribe(self, samples, **kwargs):
        self.calls += 1
        time.sleep(self.delay)
        return [SimpleNamespace(text=self.text, no_speech_prob=0.0, avg_logprob=-0.1)], None


def _noise(seconds=1.0):
    rng = np.random.default_rng(0)
    return (0.1 * rng.standard_normal(int(16000 * seconds))).astype(np.float32)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not on PATH")
def test_decode_audio_with_ffmpeg_leaves_no_temp_files():
    before = set(glob.glob(os.path.join(tempfile.gettempdir(), "sehat-asr-*")))
    samples = asr_mod.decode_audio(tiny_wav(0.5), "audio/wav")
    assert samples.dtype == np.float32 and abs(samples.size - 8000) < 400
    samples = asr_mod.decode_audio(tiny_wav(0.5), "audio/mp4")  # seekable-container path (temp file)
    assert samples.size > 0
    with pytest.raises(asr_mod.AudioDecodeError):
        asr_mod.decode_audio(b"definitely not audio", "audio/webm")
    after = set(glob.glob(os.path.join(tempfile.gettempdir(), "sehat-asr-*")))
    assert after <= before


def test_gpu_deadline_falls_back_to_cpu_rescue(monkeypatch):
    # 0.4 s clip -> deadline max(0.3, 2.5 * 0.4) = 1.0 s, the fake GPU takes 2 s
    monkeypatch.setattr(asr_mod, "decode_audio", lambda audio, mime=None: _noise(0.4))
    engine = FasterWhisperEngine(device="cuda", rescue_model="fake-small", gpu_deadline_s=0.3)
    engine._model = FakeWhisperModel("slow gpu text", delay=2.0)
    engine.active_device = "cuda"
    engine._rescue = FakeWhisperModel("cpu rescue text")
    result = engine.transcribe(b"x", "audio/webm", "en")
    assert result.text == "cpu rescue text"
    assert "rescue" in result.timing_ms and engine.rescues == 1
    assert engine.describe()["cpu_rescue"]["used"] == 1


def test_fast_gpu_does_not_use_rescue(monkeypatch):
    monkeypatch.setattr(asr_mod, "decode_audio", lambda audio, mime=None: _noise(1.0))
    engine = FasterWhisperEngine(device="cuda", rescue_model="fake-small", gpu_deadline_s=2.0)
    engine._model = FakeWhisperModel("gpu text")
    engine.active_device = "cuda"
    rescue = FakeWhisperModel("unused")
    engine._rescue = rescue
    result = engine.transcribe(b"x", "audio/webm", "en")
    assert result.text == "gpu text" and rescue.calls == 0 and not result.no_speech


def test_silence_and_too_long(monkeypatch):
    engine = FasterWhisperEngine(device="cpu", rescue_model=None)
    engine._model = FakeWhisperModel("should not run")
    monkeypatch.setattr(asr_mod, "decode_audio", lambda audio, mime=None: np.zeros(16000, dtype=np.float32))
    assert engine.transcribe(b"x", "audio/wav", "hi").no_speech
    monkeypatch.setattr(asr_mod, "decode_audio", lambda audio, mime=None: _noise(62.0))
    with pytest.raises(asr_mod.AudioTooLong):
        engine.transcribe(b"x", "audio/wav", "hi")


def test_whisper_hallucination_on_short_clip_is_dropped(monkeypatch):
    monkeypatch.setattr(asr_mod, "decode_audio", lambda audio, mime=None: _noise(1.0))
    engine = FasterWhisperEngine(device="cpu", rescue_model=None)
    engine._model = FakeWhisperModel("Thank you.")
    result = engine.transcribe(b"x", "audio/wav", "en")
    assert result.text == "" and result.no_speech


def test_router_sends_languages_to_their_engines():
    class Stub:
        def __init__(self, name):
            self.name = name
            self.model_name = name
            self.ready = True

        def transcribe(self, audio, mime, language):
            return ASRResult(self.name, language, False, 1.0, {})

        def describe(self):
            return {"engine": self.name, "model": self.name, "ready": True}

    whisper, indic = Stub("faster-whisper"), Stub("indic-conformer")
    router = ASRRouter(whisper, {lang: indic for lang in ("hi", "kn", "ta", "te")})
    assert router.transcribe(b"", "audio/webm", "en").text == "faster-whisper"
    assert router.transcribe(b"", "audio/webm", "ta").text == "indic-conformer"
    info = router.describe()
    assert info["languages"] == {"en": "faster-whisper", "hi": "indic-conformer", "kn": "indic-conformer",
                                 "ta": "indic-conformer", "te": "indic-conformer"}
    assert info["ready"] is True and len(info["engines"]) == 2


def test_stuck_gpu_is_not_waited_for_again(monkeypatch):
    # first clip: the fake GPU takes 3 s, deadline 1.0 s -> rescue; the GPU job is still running afterwards
    monkeypatch.setattr(asr_mod, "decode_audio", lambda audio, mime=None: _noise(0.4))
    engine = FasterWhisperEngine(device="cuda", rescue_model="fake-small", gpu_deadline_s=0.3)
    gpu = FakeWhisperModel("slow gpu text", delay=3.0)
    engine._model = gpu
    engine.active_device = "cuda"
    engine._rescue = FakeWhisperModel("cpu rescue text")
    assert engine.transcribe(b"x", "audio/webm", "en").text == "cpu rescue text"
    time.sleep(0.1)
    assert engine.gpu_stuck()
    started = time.perf_counter()
    second = engine.transcribe(b"x", "audio/webm", "en")
    assert second.text == "cpu rescue text"
    assert time.perf_counter() - started < 0.5  # did not wait another full deadline
    assert gpu.calls == 1 and engine.rescues == 2
