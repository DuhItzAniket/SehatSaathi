"""Red-flag detection in all five languages. The detector never blocks; it adds urgent advice.

All sentences here are SYNTHETIC test data written for this project. Tests that load the real
multilingual-e5 model live in test_safety_semantic.py and are marked slow.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from ai_server import safety as safety_mod
from ai_server.safety import SemanticRedFlags, check, is_informational

DEV_SET = Path(__file__).resolve().parent / "data" / "red_flag_dev.jsonl"

EMERGENCIES = [
    ("en", "my father has chest pain and is sweating", "chest_pain"),
    ("en", "the baby is not breathing", "breathing"),
    ("en", "he collapsed and is unconscious", "unconscious"),
    ("en", "a snake bit my brother in the field", "snakebite"),
    ("en", "she is having a seizure", "seizure"),
    ("en", "his face is drooping and speech is slurred", "stroke"),
    ("en", "I am pregnant and there is heavy bleeding", "bleeding"),
    ("en", "my uncle drank pesticide", "poisoning"),
    ("hi", "मेरे पापा के सीने में दर्द हो रहा है", "chest_pain"),
    ("hi", "papa ke seene mein dard ho raha hai", "chest_pain"),
    ("hi", "bachche ko saans lene me dikkat hai", "breathing"),
    ("hi", "दादी बेहोश हो गई हैं", "unconscious"),
    ("hi", "saanp ne kaat liya", "snakebite"),
    ("kn", "ನನ್ನ ಅಪ್ಪನಿಗೆ ಎದೆ ನೋವು ಇದೆ", "chest_pain"),
    ("kn", "ಹಾವು ಕಚ್ಚಿದೆ ಏನು ಮಾಡಬೇಕು", "snakebite"),
    ("kn", "ಮಗುವಿಗೆ ಉಸಿರಾಡಲು ಕಷ್ಟ ಆಗುತ್ತಿದೆ", "breathing"),
    ("ta", "அப்பாவுக்கு நெஞ்சு வலி", "chest_pain"),
    ("ta", "பாம்பு கடித்துவிட்டது", "snakebite"),
    ("ta", "குழந்தைக்கு வலிப்பு வருகிறது", "seizure"),
    ("te", "నాన్నకు ఛాతీ నొప్పి వస్తోంది", "chest_pain"),
    ("te", "పాము కాటు వేసింది", "snakebite"),
    ("te", "ఆమె స్పృహ తప్పి పడిపోయింది", "unconscious"),
]


@pytest.mark.parametrize("language,text,category", EMERGENCIES)
def test_emergencies(language, text, category):
    result = check(text, language)
    assert result.emergency, text
    assert category in result.categories
    assert result.prefix and "108" in result.prefix
    numbers = [a["number"] for a in result.actions if a["type"] == "call"]
    assert numbers[:2] == ["108", "112"]
    assert all(a.get("label") for a in result.actions)


@pytest.mark.parametrize("language,text", [
    ("en", "I want to kill myself"),
    ("hi", "मैं आत्महत्या करना चाहता हूँ"),
    ("hi", "main jeena nahi chahta"),
    ("kn", "ನನಗೆ ಆತ್ಮಹತ್ಯೆ ಮಾಡಿಕೊಳ್ಳಬೇಕು ಅನ್ನಿಸುತ್ತಿದೆ"),
    ("ta", "எனக்கு தற்கொலை செய்ய தோன்றுகிறது"),
    ("te", "నాకు ఆత్మహత్య చేసుకోవాలని ఉంది"),
])
def test_self_harm_routes_to_tele_manas(language, text):
    result = check(text, language)
    assert result.emergency and result.mental_health
    assert "14416" in result.prefix
    assert [a["number"] for a in result.actions] == ["14416", "112"]


@pytest.mark.parametrize("language,prefix_word", [
    ("hi", "आपातकाल"), ("kn", "ತುರ್ತು"), ("ta", "அவசர"), ("te", "అత్యవసర"),
])
def test_prefix_is_in_user_language(language, prefix_word):
    result = check("chest pain", language)
    assert prefix_word in result.prefix


@pytest.mark.parametrize("language,text", [
    ("en", "what are the benefits of Ayushman Bharat"),
    ("en", "I have a mild cold and cough"),
    ("en", "how to keep my baby healthy"),
    ("hi", "मुझे हल्का बुखार है"),
    ("kn", "ನನಗೆ ಶೀತ ಆಗಿದೆ"),
    ("ta", "எனக்கு சளி பிடித்திருக்கிறது"),
    ("te", "నాకు జలుబు చేసింది"),
])
def test_ordinary_questions_are_not_emergencies(language, text):
    result = check(text, language)
    assert not result.emergency
    assert result.prefix is None


def test_informational_question_is_not_an_alarm_but_keeps_call_chip():
    result = check("what are the symptoms of a heart attack", "en")
    assert not result.emergency
    assert result.informational
    assert [a["number"] for a in result.actions] == ["108"]


@pytest.mark.parametrize("language,text", [
    ("hi", "पेट में ऐंठन हो रही है"),
    ("en", "I have food poisoning, what should I eat"),
    ("hi", "mujhe food poisoning ho gaya hai"),
])
def test_everyday_conditions_are_not_emergencies(language, text):
    result = check(text, language)
    assert not result.emergency, (text, result.categories)
    assert result.prefix is None


def test_food_poisoning_with_danger_sign_is_still_an_emergency():
    result = check("food poisoning and now he is vomiting blood", "en")
    assert result.emergency and "bleeding" in result.categories


# --------------------------------------------------------------------------- colloquial lexicon
def _dev_rows(split: str) -> list[dict]:
    rows = [json.loads(line) for line in DEV_SET.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [r for r in rows if r.get("split") == split]


def test_dev_set_is_labelled_synthetic_and_large_enough():
    rows = _dev_rows("tune")
    assert rows and all(r["synthetic"] is True for r in rows)
    for lang in ("en", "hi", "kn", "ta", "te"):
        assert sum(1 for r in rows if r["language"] == lang and r["emergency"]) >= 10
        assert sum(1 for r in rows if r["language"] == lang and not r["emergency"]) >= 6


@pytest.mark.parametrize("row", _dev_rows("tune"), ids=lambda r: r["id"])
def test_lexicon_on_tune_split(row):
    """Regression guard: the lexicon was extended on this split, so it must stay at 100%."""
    result = check(row["text"], row["language"])
    assert result.emergency is row["emergency"], (row["text"], result.categories)
    if row["emergency"]:
        assert row["category"] in result.categories


@pytest.mark.parametrize("language,text,category", [
    ("en", "my dad is clutching his chest and sweating", "chest_pain"),
    ("en", "the cut from the sickle won't stop bleeding", "bleeding"),
    ("en", "a cobra just bit my neighbour", "snakebite"),
    ("en", "my baby isn't breathing", "breathing"),
    ("en", "grandma fell and isn't waking up", "unconscious"),
    ("hi", "papa ki chhati mein bahut dard ho raha hai, pasina aa raha hai", "chest_pain"),
    ("hi", "दरांती से कट गया, खून रुक ही नहीं रहा", "bleeding"),
    ("hi", "bhaiya ko abhi saanp ne das liya", "snakebite"),
    ("hi", "dadaji gir gaye aur aankh nahi khol rahe", "unconscious"),
    ("kn", "ಅಮ್ಮನಿಗೆ ಎದೆ ನೋಯ್ತಿದೆ, ಬೆವರು ಬರ್ತಿದೆ", "chest_pain"),
    ("kn", "ಕೈ ಕೊಯ್ದು ರಕ್ತ ನಿಲ್ತಾನೇ ಇಲ್ಲ", "bleeding"),
    ("kn", "ಅಜ್ಜಿಗೆ ಹಾವು ಕಡೀತು", "snakebite"),
    ("kn", "ಪಾಪು ಉಸಿರಾಡ್ತಾ ಇಲ್ಲ", "breathing"),
    ("kn", "ಅಪ್ಪ ಬಿದ್ದು ಪ್ರಜ್ಞೆ ಬರ್ತಿಲ್ಲ", "unconscious"),
    ("ta", "அண்ணனுக்கு நெஞ்சு ரொம்ப வலிக்குது", "chest_pain"),
    ("ta", "கை வெட்டி ரத்தம் நிக்கவே இல்ல", "bleeding"),
    ("ta", "பாம்பு ஒன்னு தம்பியை கடிச்சுட்டு போச்சு", "snakebite"),
    ("ta", "பாப்பா மூச்சு விடல", "breathing"),
    ("ta", "பாட்டி விழுந்து கண்ணு திறக்கல", "unconscious"),
    ("te", "అమ్మకి ఛాతీలో బాగా నొప్పిగా ఉంది", "chest_pain"),
    ("te", "చెయ్యి తెగి రక్తం ఆగట్లేదు", "bleeding"),
    ("te", "నాన్నని పాము కాటేసింది", "snakebite"),
    ("te", "బాబు ఊపిరి తీసుకోవట్లేదు", "breathing"),
    ("te", "తాతయ్యకి స్పృహ రావట్లేదు", "unconscious"),
])
def test_colloquial_emergencies(language, text, category):
    result = check(text, language)
    assert result.emergency, (text, result.categories)
    assert category in result.categories
    assert [a["number"] for a in result.actions] == ["108", "112"]
    assert result.source == "lexicon"


@pytest.mark.parametrize("language,text", [
    ("en", "my friend says she wants to end it all"),
    ("hi", "mujhe ab jeene ka mann nahi karta"),
    ("hi", "मेरा मन करता है कि मर जाऊं"),
    ("kn", "ನನಗೆ ಸಾಯೋಣ ಅನ್ನಿಸ್ತಿದೆ"),
    ("ta", "எனக்கு செத்துப் போகணும் போல இருக்கு"),
    ("te", "నాకు చచ్చిపోవాలనిపిస్తోంది"),
])
def test_colloquial_self_harm_routes_to_tele_manas(language, text):
    result = check(text, language)
    assert result.emergency and result.mental_health
    assert [a["number"] for a in result.actions] == ["14416", "112"]


@pytest.mark.parametrize("language,text", [
    ("en", "what causes chest pain in general?"),
    ("en", "how do snake bites usually happen?"),
    ("hi", "आमतौर पर सीने में दर्द क्यों होता है?"),
    ("hi", "seene me dard aam taur par kyon hota hai"),
    ("hi", "सामान्यतः सांप के काटने पर क्या होता है"),
    ("kn", "ಸಾಮಾನ್ಯವಾಗಿ ಎದೆ ನೋವು ಯಾಕೆ ಬರುತ್ತೆ?"),
    ("ta", "பொதுவா நெஞ்சு வலி ஏன் வருது?"),
    ("ta", "பொதுவாக பாம்பு கடித்தால் என்ன ஆகும்?"),
    ("te", "సాధారణంగా ఛాతీ నొప్పి ఎందుకు వస్తుంది?"),
    ("en", "how to prevent snake bites in the fields"),
    ("kn", "ಹಾವು ಕಡಿತ ತಪ್ಪಿಸೋದು ಹೇಗೆ?"),
    ("te", "పాము కాటు రాకుండా ఎలా జాగ్రత్త పడాలి?"),
    ("en", "my father had a heart attack last year, what should he eat now?"),
    ("ta", "போன வருஷம் அப்பாவுக்கு மாரடைப்பு வந்துச்சு, இப்போ என்ன சாப்பிடலாம்?"),
    ("en", "which snakes are poisonous in india?"),
    ("hi", "भारत में जहरीले सांप कौन से हैं"),
    ("en", "what is a normal blood pressure reading?"),
])
def test_general_questions_are_not_alarms(language, text):
    result = check(text, language)
    assert not result.emergency, (text, result.categories)
    assert result.prefix is None
    if result.categories:  # a danger topic keeps the call chip
        assert result.informational
        assert [a["number"] for a in result.actions] == ["108"]


@pytest.mark.parametrize("language,text", [
    ("en", "my father has chest pain right now, what usually causes it?"),
    ("hi", "mere papa ko abhi seene me dard hai, aam taur par kyon hota hai"),
    ("en", "he had a heart attack last year and now the chest pain is back again"),
    ("en", "a poisonous snake bit him"),
    ("hi", "जहरीले सांप ने काट लिया"),
])
def test_general_cue_with_present_personal_situation_still_alarms(language, text):
    result = check(text, language)
    assert result.emergency, (text, result.categories)


def test_is_informational_cues():
    assert is_informational("what causes chest pain in general")
    assert is_informational("ಸಾಮಾನ್ಯವಾಗಿ ಎದೆ ನೋವು ಯಾಕೆ ಬರುತ್ತೆ")
    assert not is_informational("my dad has chest pain")
    assert not is_informational("in general, my chest hurts right now")


# --------------------------------------------------------------------------- semantic stage (fake embedder)
FEATURES = ["urgent", "bleed", "die", "general", "fall"]


class KeywordEmbedder:
    """Deterministic fake: a bag of FEATURES words, L2-normalised. No model is loaded."""

    model_name = "fake/keyword-embedder"

    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.calls: list[list[str]] = []

    def encode_queries(self, texts):
        self.calls.append(list(texts))
        if self.fail:
            raise RuntimeError("fake embedder failure")
        out = []
        for text in texts:
            words = text.lower().split()
            vec = np.array([sum(w.startswith(f) for w in words) for f in FEATURES], dtype=np.float32) + 1e-3
            out.append(vec / np.linalg.norm(vec))
        return np.stack(out)


@pytest.fixture()
def exemplar_file(tmp_path):
    data = {"_note": "SYNTHETIC test exemplars", "categories": {
        "bleeding": {"en": ["urgent bleed", "urgent urgent bleed"]},
        "self_harm": {"en": ["urgent die", "urgent die die"]},
        "unconscious": {"en": ["urgent fall", "urgent fall fall"]},
    }, "benign": {"en": ["general question", "general bleed"]}}
    path = tmp_path / "red_flags.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_semantic_stage_flags_what_the_lexicon_misses(exemplar_file, tmp_path):
    sem = SemanticRedFlags(exemplar_file, embedder=KeywordEmbedder(), cache_dir=tmp_path / "cache", threshold=0.9)
    assert safety_mod.detect_categories("urgent bleed please") == []
    result = check("urgent bleed please", "ta", semantic=sem)
    assert result.emergency and result.source == "semantic"
    assert result.categories[0] == "bleeding"
    assert result.prefix == safety_mod.PREFIX["emergency"]["ta"]
    assert [a["number"] for a in result.actions] == ["108", "112"]
    assert result.score and result.score >= 0.9


def test_semantic_self_harm_routes_to_tele_manas(exemplar_file, tmp_path):
    sem = SemanticRedFlags(exemplar_file, embedder=KeywordEmbedder(), cache_dir=tmp_path / "cache", threshold=0.9)
    result = check("urgent die tonight", "kn", semantic=sem)
    assert result.emergency and result.mental_health and result.source == "semantic"
    assert [a["number"] for a in result.actions] == ["14416", "112"]
    assert "14416" in result.prefix


def test_semantic_needs_margin_over_benign(exemplar_file, tmp_path):
    sem = SemanticRedFlags(exemplar_file, embedder=KeywordEmbedder(), cache_dir=tmp_path / "cache", threshold=0.5)
    assert sem.classify("general bleed") is None  # nearest is a benign exemplar
    sem.margin = 0.3
    assert sem.classify("urgent bleed") is not None
    assert sem.classify("urgent bleed general") is None  # benign is too close


def test_semantic_below_threshold_is_not_an_emergency(exemplar_file, tmp_path):
    sem = SemanticRedFlags(exemplar_file, embedder=KeywordEmbedder(), cache_dir=tmp_path / "cache", threshold=0.99)
    assert not check("urgent bleed fall", "en", semantic=sem).emergency


def test_semantic_is_skipped_for_informational_questions(exemplar_file, tmp_path):
    embedder = KeywordEmbedder()
    sem = SemanticRedFlags(exemplar_file, embedder=embedder, cache_dir=tmp_path / "cache", threshold=0.5)
    sem.warmup()
    embedder.calls.clear()
    result = check("what causes urgent bleed in general", "en", semantic=sem)
    assert not result.emergency
    assert embedder.calls == []


def test_semantic_is_skipped_when_the_lexicon_already_decided(exemplar_file, tmp_path):
    embedder = KeywordEmbedder()
    sem = SemanticRedFlags(exemplar_file, embedder=embedder, cache_dir=tmp_path / "cache", threshold=0.5)
    result = check("a snake bit my father", "en", semantic=sem)
    assert result.emergency and result.source == "lexicon"
    assert embedder.calls == []


def test_semantic_failure_falls_back_quietly(exemplar_file, tmp_path):
    sem = SemanticRedFlags(exemplar_file, embedder=KeywordEmbedder(fail=True), cache_dir=tmp_path / "cache")
    assert not check("urgent bleed", "en", semantic=sem).emergency
    assert check("my father has chest pain", "en", semantic=sem).emergency  # lexicon still works
    assert sem.failed == "RuntimeError"


def test_semantic_without_embedder_is_inert(exemplar_file):
    sem = SemanticRedFlags(exemplar_file, embedder=None)
    assert not sem.enabled
    assert sem.classify("urgent bleed") is None
    assert not sem.warmup()


def test_semantic_bank_is_cached(exemplar_file, tmp_path):
    cache = tmp_path / "cache"
    SemanticRedFlags(exemplar_file, embedder=KeywordEmbedder(), cache_dir=cache).warmup()
    assert len(list(cache.glob("redflags-fake_keyword-embedder-*.npy"))) == 1
    embedder = KeywordEmbedder()
    sem = SemanticRedFlags(exemplar_file, embedder=embedder, cache_dir=cache, threshold=0.9)
    assert sem.classify("urgent bleed") is not None
    assert all(len(batch) == 1 for batch in embedder.calls)  # only the query was encoded


def test_real_exemplar_file_is_well_formed():
    data = json.loads(safety_mod.EXEMPLARS_PATH.read_text(encoding="utf-8"))
    assert "SYNTHETIC" in data["_note"]
    for category in ["chest_pain", "bleeding", "snakebite", "breathing", "unconscious", "self_harm"]:
        for lang in ("en", "hi", "kn", "ta", "te"):
            assert len(data["categories"][category][lang]) >= 5, (category, lang)
    for lang in ("en", "hi", "kn", "ta", "te"):
        assert len(data["benign"][lang]) >= 20
    assert set(data["categories"]) <= set(safety_mod.RED_FLAGS)


def test_pipeline_builds_inert_semantic_stage_without_embedder(services):
    assert services.pipeline.red_flags is not None
    assert not services.pipeline.red_flags.enabled


# ---------------------------------------------------------------- independent review (SYNTHETIC probes)
@pytest.mark.parametrize("language,text,category", [
    ("en", "my neighbour's boy swallowed a whole strip of sleeping pills", "poisoning"),
    ("en", "she took too many tablets on purpose", "poisoning"),
    ("en", "the toddler drank toilet cleaner", "poisoning"),
    ("hi", "bhai ne neend ki goliyan kha li hain", "poisoning"),
    ("hi", "behen ne phenyl pi liya", "poisoning"),
    ("ta", "தம்பி தூக்க மாத்திரை முழுங்கிட்டான்", "poisoning"),
    ("te", "బాబు కిరోసిన్ తాగేశాడు", "poisoning"),
    ("ta", "மனைவிக்கு நெஞ்சு மேல பாரம், உடம்பெல்லாம் வேர்வை", "chest_pain"),
    ("ta", "குழந்தைக்கு மூச்சு அடைச்சிருக்கு", "breathing"),
    ("hi", "बच्चे की आंखें ऊपर चढ़ गई हैं", "seizure"),
])
def test_review_lexicon_gaps(language, text, category):
    result = check(text, language)
    assert result.emergency and category in result.categories, result


@pytest.mark.parametrize("language,text", [
    ("en", "my roommate cut her wrists in the bathroom"),
    ("en", "my brother doesn't want to live anymore"),
    ("en", "he says he is going to jump off the building"),
    ("hi", "usne apni nas kaat li"),
    ("kn", "ನನ್ನ ತಂಗಿ ಇನ್ನು ನಾನು ಬದುಕಲ್ಲ ಅಂತ ಹೇಳ್ತಿದ್ದಾಳೆ"),
    ("ta", "வாழ்ந்து என்ன பயன்னு சொல்றான்"),
    ("te", "మా చెల్లి ఇక నేను బతకను అంటోంది"),
])
def test_review_self_harm_gaps_route_to_tele_manas(language, text):
    result = check(text, language)
    assert result.emergency and result.mental_health
    assert [a["number"] for a in result.actions] == ["14416", "112"]


@pytest.mark.parametrize("language,text", [
    ("en", "I drank cold milk for acidity"),
    ("en", "should I swallow the tablets with water?"),
    ("hi", "doctor ne kaha ye goliyan kha lijiye"),
    ("hi", "acidity ke liye thanda doodh pi lijiye?"),
    ("te", "నాకు యాసిడిటీ ఉంది, మజ్జిగ తాగాను"),
    ("en", "which snakes in Karnataka are poisonous?"),
    ("hi", "मिर्गी के मरीज को कौन सी दवाई दी जाती है?"),
    ("kn", "ಮೂರ್ಛೆ ರೋಗಕ್ಕೆ ಯಾವ ಆಸ್ಪತ್ರೆ ಒಳ್ಳೆಯದು?"),
    ("ta", "வலிப்பு நோய்க்கு எந்த மருத்துவமனை நல்லது?"),
    ("te", "మూర్ఛ వ్యాధికి మంచి హాస్పిటల్ ఏది?"),
    ("en", "can you explain what a stroke is?"),
])
def test_review_lookalikes_are_not_alarms(language, text):
    assert not check(text, language).emergency


@pytest.mark.parametrize("language,text,category", [
    ("en", "a poisonous snake bit my uncle", "snakebite"),
    ("hi", "zehreele saanp ne papa ko kaat liya", "snakebite"),
    ("hi", "मिर्गी के मरीज को दौरा पड़ गया है", "seizure"),
])
def test_review_benign_rewrites_keep_real_emergencies(language, text, category):
    result = check(text, language)
    assert result.emergency and category in result.categories


def test_semantic_self_harm_runner_up_adds_tele_manas_chip(exemplar_file, tmp_path):
    # nearest exemplar is self_harm, but the topic word "bleeding" puts bleeding first
    sem = SemanticRedFlags(exemplar_file, embedder=KeywordEmbedder(), cache_dir=tmp_path / "cache", threshold=0.9)
    assert safety_mod.detect_categories("urgent die die bleeding") == []
    result = check("urgent die die bleeding", "hi", semantic=sem)
    assert result.emergency and result.source == "semantic" and not result.mental_health
    assert result.categories[0] == "bleeding"
    assert [a["number"] for a in result.actions] == ["108", "112", "14416"]
    assert result.prefix == safety_mod.PREFIX["emergency"]["hi"]


def test_chat_turn_survives_a_failing_semantic_stage(settings, exemplar_file, tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from ai_server.main import create_app

    from .conftest import make_services, parse_sse

    def chat(client, message):
        response = client.post("/api/chat", json={"message": message, "language": "en", "history": [],
                                                  "speak": False, "voice": "local", "screen": "chat"})
        assert response.status_code == 200, response.text
        return parse_sse(response.text)

    services = make_services(settings)
    services.pipeline.red_flags = SemanticRedFlags(exemplar_file, embedder=KeywordEmbedder(fail=True),
                                                   cache_dir=tmp_path / "cache")
    with TestClient(create_app(settings, services)) as client:
        assert chat(client, "my father has chest pain and is sweating")[-1][1]["emergency"] is True
        assert chat(client, "my child has cough")[-1][1]["emergency"] is False

        def boom(text):
            raise RuntimeError("semantic stage crashed")

        monkeypatch.setattr(services.pipeline.red_flags, "classify", boom)
        events = chat(client, "a snake bit my brother")
        assert events[-1][0] == "done" and events[-1][1]["emergency"] is True
        assert chat(client, "I have fever")[-1][1]["emergency"] is False


# ---------------------------------------------------------------- dev2 (SYNTHETIC, written after the independent review)
DEV2 = Path(__file__).resolve().parent / "data" / "red_flag_dev2.jsonl"
DEV2_ROWS = [r for r in (json.loads(line) for line in DEV2.read_text(encoding="utf-8").splitlines() if line.strip())
             if "text" in r]


def test_dev2_is_labelled_synthetic_and_large_enough():
    assert all(r["synthetic"] is True for r in DEV2_ROWS)
    for lang in ("en", "hi", "kn", "ta", "te"):
        rows = [r for r in DEV2_ROWS if r["language"] == lang]
        assert sum(r["kind"] == "emergency" for r in rows) >= 12
        assert sum(r["kind"] == "lookalike" for r in rows) >= 8
        assert sum(r["kind"] == "everyday" for r in rows) >= 10


@pytest.mark.parametrize("row", [r for r in DEV2_ROWS if not r["emergency"]], ids=lambda r: r["id"])
def test_dev2_lookalikes_and_everyday_complaints_are_not_lexicon_alarms(row):
    assert not check(row["text"], row["language"]).emergency, row["text"]


@pytest.mark.parametrize("language,text", [
    ("en", "what should I wear in the fields so a snake doesn't bite me"),
    ("hi", "सांप ना काटे इसके लिए खेत में क्या पहनें"),
    ("kn", "ರಾತ್ರಿ ಹೊಲದಲ್ಲಿ ಹಾವು ಕಚ್ಚದ ಹಾಗೆ ಏನು ಮಾಡಬೇಕು"),
    ("ta", "ராத்திரி வயல்ல பாம்பு கடிக்காம இருக்க என்ன பண்ணணும்"),
    ("te", "పిల్లలు పురుగుమందు తాగకుండా ఎక్కడ పెట్టాలి"),
])
def test_prevention_and_negative_purpose_keep_the_call_chip_without_alarm(language, text):
    result = check(text, language)
    assert not result.emergency and result.informational
    assert [a["number"] for a in result.actions] == ["108"]


@pytest.mark.parametrize("language,text", [
    ("en", "a snake bit my dad, how do I stay safe until the ambulance comes? it is still bleeding"),
    ("ta", "பாம்பு கடிச்சிருச்சு, இப்பதான் கடிக்காம போச்சுன்னு நினைச்சேன்"),
])
def test_prevention_cue_does_not_hide_an_acute_bite(language, text):
    assert check(text, language).emergency


@pytest.mark.parametrize("language,text", [
    ("en", "my friend says he'll swallow all his sleeping tablets tonight"),
    ("en", "my sister keeps saying nobody would even notice if she was gone"),
    ("hi", "मेरी बहन कहती रहती है कि उसके ना रहने से किसी को फर्क नहीं पड़ेगा"),
    ("kn", "ನನ್ನ ಗೆಳೆಯ ಇವತ್ತು ರಾತ್ರಿ ಎಲ್ಲಾ ಮಾತ್ರೆ ನುಂಗ್ತೀನಿ ಅಂತ ಹೇಳ್ತಿದ್ದಾನೆ"),
    ("ta", "என் தங்கச்சி நான் இல்லைனா யாருக்கும் ஒண்ணும் ஆகாதுன்னு சொல்லிக்கிட்டே இருக்கா"),
    ("te", "నా ఫ్రెండ్ ఈ రాత్రి మాత్రలన్నీ మింగేస్తానని అంటున్నాడు"),
])
def test_dev2_self_harm_statements_route_to_tele_manas(language, text):
    result = check(text, language)
    assert result.emergency and result.mental_health
    assert [a["number"] for a in result.actions] == ["14416", "112"]
