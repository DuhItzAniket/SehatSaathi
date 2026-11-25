"""Reply-language detection: typed scripts, Hinglish, and spoken language-ID decisions (synthetic)."""

import pytest

from ai_server.langid import choose_spoken_language, detect_text_language


@pytest.mark.parametrize("text,preferred,expected", [
    ("मुझे दो दिन से बुखार है", "en", "hi"),
    ("ನನಗೆ ಜ್ವರ ಇದೆ", "en", "kn"),
    ("எனக்கு காய்ச்சல் உள்ளது", "hi", "ta"),
    ("నాకు జ్వరం ఉంది", "kn", "te"),
    ("mujhe bukhar hai kya karu", "en", "hi"),
    ("bukhar", "en", "hi"),
    ("I have fever since two days", "hi", "en"),
    ("I have fever since two days", "kn", "en"),
    ("I have fever since two days", "en", "en"),
    ("108", "ta", "ta"),
    ("PM-JAY ಕಾರ್ಡ್ ಹೇಗೆ ಪಡೆಯುವುದು", "en", "kn"),
])
def test_detect_text_language(text, preferred, expected):
    assert detect_text_language(text, preferred)[0] == expected


def test_english_words_that_look_hindi_are_not_hinglish():
    # "sir", "pet", "din" are English words too and are deliberately not markers
    assert detect_text_language("my pet dog bit me sir", "en")[0] == "en"


def test_spoken_language_switches_only_when_confident():
    assert choose_spoken_language("en", {"en": 0.05, "hi": 0.93, "kn": 0.01, "ta": 0.005, "te": 0.005})[0] == "hi"
    assert choose_spoken_language("en", {"en": 0.40, "hi": 0.55, "kn": 0.02, "ta": 0.02, "te": 0.01})[0] == "en"
    assert choose_spoken_language("hi", {"en": 0.9, "hi": 0.1})[0] == "en"


def test_dravidian_confusions_need_more_confidence():
    assert choose_spoken_language("kn", {"kn": 0.2, "te": 0.78, "ta": 0.01, "hi": 0.005, "en": 0.005})[0] == "kn"
    assert choose_spoken_language("kn", {"kn": 0.05, "te": 0.93, "ta": 0.01, "hi": 0.005, "en": 0.005})[0] == "te"


def test_short_or_missing_language_id_keeps_selection():
    assert choose_spoken_language("ta", None)[0] == "ta"
    assert choose_spoken_language("ta", {"en": 0.99}, duration_s=0.6)[0] == "ta"


# ---- Dravidian disambiguation in the ASR router (fakes; no models)

def _router(monkeypatch, whisper_probs, confidences):
    import numpy as np

    from ai_server import asr as asr_mod

    class FakeWhisper:
        name = "faster-whisper"

        def detect_language(self, samples, candidates, wait_s=3.0):
            return dict(whisper_probs)

        def transcribe(self, audio, mime, language):
            return asr_mod.ASRResult(f"whisper-{language}", language, False, 2.0, {"asr": 1})

    class FakeIndic:
        name = "indic-conformer"

        def decode_candidates(self, samples, languages):
            return {lang: (f"text-{lang}", confidences[lang]) for lang in languages}

        def transcribe(self, audio, mime, language):
            return asr_mod.ASRResult(f"indic-{language}", language, False, 2.0, {"asr": 1})

    indic = FakeIndic()
    router = asr_mod.ASRRouter(FakeWhisper(), {c: indic for c in ("hi", "kn", "ta", "te")})
    tone = (0.1 * np.sin(np.arange(32000) / 10)).astype(np.float32)
    monkeypatch.setattr(asr_mod, "decode_audio", lambda audio, mime=None, timeout_s=30.0: tone)
    return router


def test_kannada_speech_called_tamil_by_whisper_is_fixed_by_confidence(monkeypatch):
    router = _router(monkeypatch, {"en": 0.01, "hi": 0.01, "kn": 0.03, "ta": 0.94, "te": 0.01}, {"kn": 0.91, "ta": 0.62, "te": 0.70})
    result = router.transcribe_auto(b"x", "audio/wav", "kn")
    assert result.language == "kn" and result.text == "text-kn"
    result = router.transcribe_auto(b"x", "audio/wav", "en")
    assert result.language == "kn" and result.language_reason == "indic_confidence"


def test_english_speech_is_not_sent_through_the_dravidian_check(monkeypatch):
    router = _router(monkeypatch, {"en": 0.95, "hi": 0.02, "kn": 0.01, "ta": 0.01, "te": 0.01}, {"kn": 0.9, "ta": 0.9, "te": 0.9})
    result = router.transcribe_auto(b"x", "audio/wav", "en")
    assert result.language == "en" and result.text == "whisper-en"
