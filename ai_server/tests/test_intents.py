"""Navigation intents in English, Hindi (Devanagari + romanised), Kannada, Tamil and Telugu.

The rule stage runs without any model. The `slow` test also loads multilingual-e5 for the
exemplar nearest-neighbour stage and checks that real questions stay "chat".
"""

from __future__ import annotations

import json

import pytest

from ai_server.config import load_settings
from ai_server.intents import IntentDetector

from .conftest import ROOT

EXEMPLARS = ROOT / "ai_server" / "data" / "intent_exemplars.json"


@pytest.fixture(scope="module")
def detector() -> IntentDetector:
    return IntentDetector(EXEMPLARS, embedder=None)


COMMANDS = [
    # (language, utterance, intent, action)
    ("en", "open schemes", "navigate", {"type": "navigate", "screen": "schemes"}),
    ("en", "show me the government schemes", "navigate", {"type": "navigate", "screen": "schemes"}),
    ("en", "health topics", "navigate", {"type": "navigate", "screen": "health"}),
    ("en", "open emergency", "navigate", {"type": "navigate", "screen": "emergency"}),
    ("en", "open settings", "navigate", {"type": "navigate", "screen": "settings"}),
    ("en", "call ambulance", "call", {"type": "call", "number": "108"}),
    ("en", "call 112", "call", {"type": "call", "number": "112"}),
    ("en", "I need an ambulance", "call", {"type": "call", "number": "108"}),
    ("en", "change language to Tamil", "set_language", {"type": "set_language", "language": "ta"}),
    ("en", "talk in Kannada", "set_language", {"type": "set_language", "language": "kn"}),
    ("en", "find hospital near Mysuru", "open_maps", {"type": "open_maps", "query": "hospital near Mysuru"}),
    ("en", "where is the nearest PHC", "open_maps", {"type": "open_maps", "query": "primary health centre near me"}),
    ("en", "go back", "back", {"type": "back"}),
    ("en", "stop", "stop", {"type": "stop"}),
    ("en", "repeat that", "repeat", {"type": "repeat"}),
    ("en", "clear chat", "clear", {"type": "clear"}),
    ("hi", "योजना दिखाओ", "navigate", {"type": "navigate", "screen": "schemes"}),
    ("hi", "yojana dikhao", "navigate", {"type": "navigate", "screen": "schemes"}),
    ("hi", "सेटिंग्स खोलो", "navigate", {"type": "navigate", "screen": "settings"}),
    ("hi", "इमरजेंसी खोलो", "navigate", {"type": "navigate", "screen": "emergency"}),
    ("hi", "108 ko call karo", "call", {"type": "call", "number": "108"}),
    ("hi", "एम्बुलेंस बुलाओ", "call", {"type": "call", "number": "108"}),
    ("hi", "tamil mein bolo", "set_language", {"type": "set_language", "language": "ta"}),
    ("hi", "हिंदी में बात करो", "set_language", {"type": "set_language", "language": "hi"}),
    ("hi", "वापस जाओ", "back", {"type": "back"}),
    ("hi", "रुको", "stop", {"type": "stop"}),
    ("hi", "फिर से बोलो", "repeat", {"type": "repeat"}),
    ("hi", "chat saaf karo", "clear", {"type": "clear"}),
    ("kn", "ಯೋಜನೆಗಳನ್ನು ತೋರಿಸು", "navigate", {"type": "navigate", "screen": "schemes"}),
    ("kn", "ಸೆಟ್ಟಿಂಗ್ಸ್ ತೆರೆಯಿರಿ", "navigate", {"type": "navigate", "screen": "settings"}),
    ("kn", "ಆಂಬ್ಯುಲೆನ್ಸ್ ಕರೆಸಿ", "call", {"type": "call", "number": "108"}),
    ("kn", "ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡು", "set_language", {"type": "set_language", "language": "kn"}),
    ("kn", "ಹಿಂದೆ ಹೋಗು", "back", {"type": "back"}),
    ("kn", "ನಿಲ್ಲಿಸು", "stop", {"type": "stop"}),
    ("kn", "ಮತ್ತೆ ಹೇಳಿ", "repeat", {"type": "repeat"}),
    ("ta", "திட்டங்களைக் காட்டு", "navigate", {"type": "navigate", "screen": "schemes"}),
    ("ta", "அமைப்புகளைத் திற", "navigate", {"type": "navigate", "screen": "settings"}),
    ("ta", "ஆம்புலன்ஸை அழையுங்கள்", "call", {"type": "call", "number": "108"}),
    ("ta", "தமிழில் பேசு", "set_language", {"type": "set_language", "language": "ta"}),
    ("ta", "பின்னால் போ", "back", {"type": "back"}),
    ("ta", "நிறுத்து", "stop", {"type": "stop"}),
    ("ta", "மீண்டும் சொல்லுங்கள்", "repeat", {"type": "repeat"}),
    ("te", "పథకాలు చూపించు", "navigate", {"type": "navigate", "screen": "schemes"}),
    ("te", "సెట్టింగ్స్ తెరవండి", "navigate", {"type": "navigate", "screen": "settings"}),
    ("te", "అంబులెన్స్ పిలవండి", "call", {"type": "call", "number": "108"}),
    ("te", "తెలుగులో మాట్లాడు", "set_language", {"type": "set_language", "language": "te"}),
    ("te", "వెనక్కి వెళ్ళు", "back", {"type": "back"}),
    ("te", "ఆపు", "stop", {"type": "stop"}),
    ("te", "మళ్ళీ చెప్పండి", "repeat", {"type": "repeat"}),
]


@pytest.mark.parametrize("language,text,intent,action", COMMANDS)
def test_commands(detector, language, text, intent, action):
    result = detector.detect(text, language)
    assert result.intent == intent, (text, result)
    assert result.action == action
    assert 0.5 <= result.confidence <= 1.0
    if intent in {"navigate", "call", "open_maps", "set_language", "clear", "back"}:
        assert result.confirmation_text


@pytest.mark.parametrize("language,text", [
    ("hi", "मैसूर के पास अस्पताल दिखाओ"),
    ("kn", "ಮೈಸೂರು ಹತ್ತಿರ ಆಸ್ಪತ್ರೆ ಹುಡುಕಿ"),
    ("ta", "மைசூருக்கு அருகில் மருத்துவமனை தேடு"),
    ("te", "మైసూరు దగ్గర ఆసుపత్రి వెతకండి"),
])
def test_maps_extracts_native_place(detector, language, text):
    result = detector.detect(text, language)
    assert result.intent == "open_maps"
    query = result.action["query"]
    assert query.startswith("hospital near ") and query != "hospital near me"


def test_confirmation_is_in_user_language(detector):
    assert "योजना" in detector.detect("yojana dikhao", "hi").confirmation_text
    assert "ಯೋಜನೆ" in detector.detect("ಯೋಜನೆಗಳನ್ನು ತೋರಿಸು", "kn").confirmation_text
    assert "திட்ட" in detector.detect("திட்டங்களைக் காட்டு", "ta").confirmation_text
    assert "పథకా" in detector.detect("పథకాలు చూపించు", "te").confirmation_text
    # a language switch confirms in the new language
    assert "தமிழ" in detector.detect("change language to Tamil", "en").confirmation_text


NOT_COMMANDS = [
    ("en", "how do I apply for Ayushman card"),
    ("en", "what are the benefits of PM-JAY"),
    ("en", "I have fever since two days"),
    ("en", "my child has diarrhoea what should I do"),
    ("en", "which hospital should I go to for dengue"),
    ("en", "what is the ambulance number"),
    ("en", "is there a scheme for pregnant women"),
    ("en", "tell me about schemes for farmers"),
    ("en", "stop smoking tips"),
    ("en", "how to stop vomiting"),
    ("en", "what is kannada for fever"),
    ("en", "my back pain is very bad"),
    ("hi", "आयुष्मान कार्ड कैसे बनवाएं"),
    ("hi", "ayushman card ke liye kaise apply kare"),
    ("hi", "mujhe bukhar hai kya karu"),
    ("hi", "bachche ko dast ho rahe hain"),
    ("hi", "yojana kya hai mere liye"),
    ("kn", "ನನಗೆ ಜ್ವರ ಇದೆ ಏನು ಮಾಡಬೇಕು"),
    ("kn", "ಆಯುಷ್ಮಾನ್ ಕಾರ್ಡ್‌ಗೆ ಅರ್ಜಿ ಹೇಗೆ ಹಾಕುವುದು"),
    ("kn", "ಗರ್ಭಿಣಿಯರಿಗೆ ಯಾವ ಯೋಜನೆ ಇದೆ"),
    ("ta", "எனக்கு காய்ச்சல் இருக்கு என்ன செய்வது"),
    ("ta", "முதலமைச்சர் காப்பீட்டுத் திட்டத்திற்கு எப்படி விண்ணப்பிப்பது"),
    ("ta", "கர்ப்பிணிகளுக்கு என்ன திட்டம் இருக்கிறது"),
    ("te", "నాకు జ్వరం ఉంది ఏం చేయాలి"),
    ("te", "ఆరోగ్యశ్రీ కార్డు ఎలా పొందాలి"),
    ("te", "గర్భిణీ స్త్రీలకు ఏ పథకం ఉంది"),
]


@pytest.mark.parametrize("language,text", NOT_COMMANDS)
def test_questions_stay_chat(detector, language, text):
    result = detector.detect(text, language)
    assert result.intent == "chat", (text, result)
    assert result.action is None


def test_extra_scheme_names_force_chat(detector):
    detector.extra_scheme_names = ["synthcover"]
    try:
        assert detector.detect("open synthcover", "en").intent == "chat"
    finally:
        detector.extra_scheme_names = []


def test_empty_text_is_chat(detector):
    assert detector.detect("   ", "en").intent == "chat"


def test_exemplar_bank_has_eight_per_intent_per_language():
    data = json.loads(EXEMPLARS.read_text(encoding="utf-8"))["intents"]
    assert "chat" in data
    for label, by_lang in data.items():
        for lang in ("en", "hi", "kn", "ta", "te"):
            assert len(by_lang.get(lang, [])) >= 8, (label, lang)


@pytest.mark.slow
def test_embedding_stage_keeps_questions_as_chat_and_catches_paraphrases():
    from ai_server.rag import E5Embedder

    settings = load_settings()
    detector = IntentDetector(EXEMPLARS, E5Embedder(settings.embed_model), threshold=settings.intent_threshold,
                              margin=settings.intent_margin, cache_dir=settings.cache_dir)
    for language, text in NOT_COMMANDS:
        assert detector.detect(text, language).intent == "chat", text
    for language, text, intent, action in COMMANDS:
        assert detector.detect(text, language).intent == intent, text


# IndicConformer writes helpline numbers as words (synthetic transcripts in its output style).
SPOKEN_CALLS = [
    ("hi", "एक सौ आठ पर कॉल करें", "108"),
    ("hi", "एक सौ बारह पर कॉल करो", "112"),
    ("hi", "108 नंबर पर कॉल करो", "108"),
    ("en", "call one hundred and eight", "108"),
    ("kn", "ಒಂದು ನೂರು ಎಂಟುಗೆ ಕರೆ ಮಾಡಿ", "108"),
    ("kn", "ನೂರ ಹನ್ನೆರಡು ಗೆ ಕರೆ ಮಾಡಿ", "112"),
    ("ta", "நூற்றி எட்டு ஐ அழையுங்கள்", "108"),
    ("ta", "நூற்றி பன்னிரண்டுக்கு கால் பண்ணு", "112"),
    ("te", "నూట ఎనిమిదికి కాల్ చేయండి", "108"),
    ("te", "నూట పన్నెండు కి కాల్ చేయండి", "112"),
]


@pytest.mark.parametrize("language,text,number", SPOKEN_CALLS)
def test_spoken_helpline_numbers_are_calls(detector, language, text, number):
    result = detector.detect(text, language)
    assert result.intent == "call", (text, result)
    assert result.action == {"type": "call", "number": number}
    assert number in result.confirmation_text


@pytest.mark.parametrize("language,text", [
    ("en", "what is the ambulance number"),
    ("hi", "ambulance ka number batao"),
    ("hi", "एम्बुलेंस का नंबर क्या है"),
])
def test_asking_for_a_number_is_not_a_call(detector, language, text):
    assert detector.detect(text, language).intent == "chat"


@pytest.mark.parametrize("language,text", [
    ("en", "Drink clean water and rest. Call 108 if there are danger signs."),
    ("hi", "अगर सांस फूले तो 108 पर कॉल करना चाहिए"),
    ("kn", "ಅಪಾಯದ ಲಕ್ಷಣಗಳಿದ್ದರೆ ಒಂದು ನೂರು ಎಂಟುಗೆ ಕರೆ ಮಾಡಿ"),
    ("ta", "ஆபத்து அறிகுறிகள் இருந்தால் நூற்றி எட்டு ஐ அழையுங்கள்"),
    ("te", "ప్రమాద సంకేతాలు ఉంటే నూట ఎనిమిదికి కాల్ చేయండి"),
])
def test_conditional_sentences_are_not_calls(detector, language, text):
    assert detector.detect(text, language).intent == "chat", text


# SYNTHETIC colloquial navigation set written after Tamil call/back/maps confusions (tests/data/nav_dev2.jsonl)
NAV2 = [r for r in (json.loads(line) for line in (ROOT / "ai_server" / "tests" / "data" / "nav_dev2.jsonl")
                    .read_text(encoding="utf-8").splitlines() if line.strip()) if "text" in r]


def test_nav_dev2_is_labelled_synthetic_and_large_enough():
    assert all(r["synthetic"] is True for r in NAV2)
    for lang in ("en", "hi", "kn", "ta", "te"):
        rows = [r for r in NAV2 if r["language"] == lang]
        assert len(rows) >= 15 and sum(r["intent"] == "chat" for r in rows) >= 5


@pytest.mark.parametrize("row", NAV2, ids=lambda r: r["id"])
def test_nav_dev2_rules(detector, row):
    result = detector.detect(row["text"], row["language"])
    assert result.intent == row["intent"], (row["text"], result)
    if row["intent"] == "call":
        assert result.action["number"] == row["number"]
    if row["intent"] == "navigate":
        assert result.action["screen"] == row["screen"]


@pytest.mark.parametrize("text,place", [("மதுரைல ஆஸ்பத்திரி காட்டு", "மதுரை"), ("சேலம் பக்கத்துல அரசு ஆஸ்பத்திரி", "சேலம்")])
def test_tamil_maps_keeps_the_place(detector, text, place):
    result = detector.detect(text, "ta")
    assert result.intent == "open_maps" and place in result.action["query"]


def test_tamil_hospital_screen_is_not_a_place(detector):
    assert detector.detect("ஹாஸ்பிடல் பக்கம் காட்டு", "ta").intent == "navigate"
