"""Wake-word spotting on transcripts (synthetic strings)."""

import pytest

from ai_server.wake import split_wake


@pytest.mark.parametrize("text,rest", [
    ("Sesha, I have fever since two days", "I have fever since two days"),
    ("Shesha what is PM-JAY", "what is PM-JAY"),
    ("Hey Sesha. Open schemes", "Open schemes"),
    ("ok seesha", ""),
    ("सेशा मुझे दो दिन से बुखार है", "मुझे दो दिन से बुखार है"),
    ("शेषा, बुखार", "बुखार"),
    ("से शा मुझे खांसी है", "मुझे खांसी है"),
    ("शषा मुझे दो दिन से बुख़ार है", "मुझे दो दिन से बुख़ार है"),  # as IndicConformer writes it
    ("Seshah, Mujhe 2 Dins Se Bukhar Hai.", "Mujhe 2 Dins Se Bukhar Hai."),
    ("ಸೇಶಾ ನನಗೆ ಜ್ವರ ಇದೆ", "ನನಗೆ ಜ್ವರ ಇದೆ"),
    ("ಶೇಷ ಆಸ್ಪತ್ರೆ ಹುಡುಕಿ", "ಆಸ್ಪತ್ರೆ ಹುಡುಕಿ"),
    ("சேஷா எனக்கு காய்ச்சல்", "எனக்கு காய்ச்சல்"),
    ("சேசா", ""),
    ("శేషా నాకు జ్వరం ఉంది", "నాకు జ్వరం ఉంది"),
    ("సేషా", ""),
])
def test_wake_word_found(text, rest):
    assert split_wake(text) == (True, rest)


@pytest.mark.parametrize("text", [
    "I have fever since two days",
    "मुझे दो दिन से बुखार है",
    "शिशु को बुखार है",          # shishu (infant): wrong vowels
    "sasta medicine kahan milegi",  # extra consonant
    "शशि को बुखार है",           # Shashi (a name): wrong final vowel
    "ससुर जी को खांसी है",        # sasur (father-in-law): extra consonant
    "my son Sesha has fever",       # not at the start
    "ನನಗೆ ಜ್ವರ ಇದೆ",
    "",
])
def test_wake_word_not_found(text):
    assert split_wake(text)[0] is False


# ---- keyword spotting on timestamped words (synthetic)

from ai_server.wake import is_wake_token_fuzzy, spot_in_words  # noqa: E402


@pytest.mark.parametrize("token", ["Sesha", "Sesha,", "Seshu", "Sessha", "Shesha.", "seesha", "Sasha", "सेशा", "ಶೇಷಾ"])
def test_fuzzy_wake_tokens(token):
    assert is_wake_token_fuzzy(token)


@pytest.mark.parametrize("token", ["Sister", "Seven", "Shashi", "Saturday", "She", "Sahib", "shishu"])
def test_fuzzy_rejects_other_words(token):
    assert not is_wake_token_fuzzy(token)


def test_spot_in_words_returns_end_of_wake_word():
    words = [(" Hey", 0.2), (" Sesha,", 0.71), (" mujhe", 1.1), (" bukhar", 1.5)]
    assert spot_in_words(words) == 0.71
    assert spot_in_words([(" Se", 0.3), ("sha", 0.6), (" fever", 1.0)]) == 0.6
    assert spot_in_words([(" My", 0.2), (" son", 0.4), (" Sesha", 0.8)]) is None
    assert spot_in_words([]) is None


def test_router_cuts_question_after_spotted_wake_word(monkeypatch):
    import numpy as np

    from ai_server import asr as asr_mod

    tone = (0.2 * np.sin(np.arange(int(3.0 * 16000)) / 7)).astype(np.float32)
    monkeypatch.setattr(asr_mod, "decode_audio", lambda audio, mime=None, timeout_s=30.0: tone)
    seen = {}

    class Spotter:
        name = "faster-whisper"

        def spot_wake(self, samples):
            return 0.8

        def transcribe(self, audio, mime, language):
            seen["bytes"] = len(audio)
            return asr_mod.ASRResult("मुझे बुखार है", language, False, 2.2, {"asr": 5})

    router = asr_mod.ASRRouter(Spotter(), {})
    result, found = router.transcribe_wake(b"x", "audio/wav", "hi", auto=False)
    assert found and result.text == "मुझे बुखार है"
    assert seen["bytes"] < 3.0 * 16000 * 2  # only the audio after the wake word was transcribed


def test_router_falls_back_to_transcript_match(monkeypatch):
    import numpy as np

    from ai_server import asr as asr_mod

    tone = (0.2 * np.sin(np.arange(32000) / 7)).astype(np.float32)
    monkeypatch.setattr(asr_mod, "decode_audio", lambda audio, mime=None, timeout_s=30.0: tone)

    class Plain:
        name = "faster-whisper"

        def spot_wake(self, samples):
            return None

        def transcribe(self, audio, mime, language):
            return asr_mod.ASRResult(self.text, language, False, 2.0, {})

    plain = Plain()
    router = asr_mod.ASRRouter(plain, {})
    plain.text = "सेशा मुझे खांसी है"
    assert router.transcribe_wake(b"x", "audio/wav", "hi", auto=False)[1] is True
    plain.text = "आज बाज़ार बंद है"
    assert router.transcribe_wake(b"x", "audio/wav", "hi", auto=False)[1] is False


def test_primed_pass_rejects_prompt_echo_and_low_confidence():
    from ai_server.wake import spot_primed_words

    # observed on an ordinary Tamil sentence: the prompt echoed back with zero-length words
    echo = [("Sesha.", 0.0, 0.44, 0.0), ("Hey", 0.52, 0.52, 0.0), ("Sesha.", 0.52, 1.08, 0.5), ("Hey", 1.1, 1.1, 0.08)]
    assert spot_primed_words(echo) is None
    assert spot_primed_words([("Sesha.", 0.0, 0.7, 0.2)]) is None  # too unsure
    # observed on a real "SeSha" (synthetic voice): one normal word with ~0.5 probability
    assert spot_primed_words([("Sesha.", 0.0, 0.7, 0.52)]) == 0.7
    assert spot_primed_words([("Hey", 0.0, 0.25, 0.9), ("Sesha,", 0.25, 0.8, 0.6), ("mujhe", 0.9, 1.2, 0.7)]) == 0.8
