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
