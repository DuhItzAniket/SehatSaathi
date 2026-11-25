"""Unit tests for the TTS text preparation (synthetic strings only).

  python -m pytest speech_workers/test_tts_text.py -q
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import tts_text as T  # noqa: E402


def test_number_words_per_language():
    assert T.number_words(21, "hi") == "इक्कीस"
    assert T.number_words(500000, "hi") == "पाँच लाख"
    assert T.number_words(21, "kn") == "ಇಪ್ಪತ್ತೊಂದು"
    assert T.number_words(23, "kn") == "ಇಪ್ಪತ್ಮೂರು"
    assert T.number_words(500000, "kn") == "ಐದು ಲಕ್ಷ"
    assert T.number_words(150000, "ta") == "ஒரு லட்சத்து ஐம்பது ஆயிரம்"
    assert T.number_words(150, "te") == "నూట యాభై"
    assert T.number_words(2500, "te") == "రెండు వేల ఐదు వందలు"
    assert T._en_words(500000) == "five lakh"
    assert T._en_words(1234567) == "twelve lakh thirty four thousand five hundred sixty seven"


def test_digits_and_phone_numbers():
    out = " ".join(T.prepare_indic("Call 104 or 9876543210", "hi", None))
    assert "एक सौ चार" in out
    assert "नौ आठ सात छह" in out
    assert "0" not in out and "9" not in out
    eng = " ".join(T.prepare_english("Call 9876543210. Cover is ₹5,00,000."))
    assert "9 8 7 6 5 4 3 2 1 0" in eng
    assert "five lakh rupees" in eng


def test_loanwords_get_native_script_and_virama():
    kn = " ".join(T.prepare_indic("Visit the doctor at the PHC.", "kn", None))
    assert "ಡಾಕ್ಟರ್" in kn  # final virama outside Hindi
    assert "ಪೀ ಎಚ್ ಸೀ" in kn
    assert not any("a" <= ch.lower() <= "z" for ch in kn)
    hi = " ".join(T.prepare_indic("Doctor से मिलें", "hi", None))
    assert "डॉक्टर" in hi


def test_conjunct_final_keeps_vowel():
    assert T.devanagari_to("आरोग्य केंद्र", "kn", long_vowels=True) == "ಆರೋಗ್ಯ ಕೇಂದ್ರ"
    assert T.devanagari_to("टेस्ट", "kn") == "ಟೆಸ್ಟ್"
    kn = " ".join(T.prepare_indic("Ayushman Bharat Yojana", "kn", None))
    assert kn == "ಆಯುಷ್ಮಾನ್ ಭಾರತ್ ಯೋಜನಾ."


def test_hinglish_to_devanagari():
    out = " ".join(T.prepare_indic("Aapko bukhar hai to paani zyada piyen", "hi", None))
    assert out.startswith("आपको बुखार है तो पानी")


def test_markdown_emoji_and_vocab_filter():
    vocab = set("अआकखगमनरलसह ाि्.,")
    out = T.prepare_indic("**नमस्ते** 😊 [link](https://x.y)", "hi", vocab)
    assert all(ch in vocab or ch == " " for s in out for ch in s)
    assert T.prepare_indic("😊 *** ###", "kn", None) == []


def test_random_input_never_raises():
    rnd = random.Random(7)
    alphabet = list("abcXYZ0129 .,;:!?-()*#_%&/'\"₹°\n") + [chr(c) for c in range(0x900, 0x980)]
    alphabet += [chr(c) for c in range(0xB80, 0xD00)] + ["😊", "‌", "।"]
    for _ in range(500):
        s = "".join(rnd.choice(alphabet) for _ in range(rnd.randint(0, 80)))
        for lang in ("hi", "kn", "ta", "te"):
            for sent in T.prepare_indic(s, lang, None):
                assert sent.strip()
        T.prepare_english(s)


def test_rupee_amounts_with_scale_words():
    assert "पाँच लाख रुपये तक" in " ".join(T.prepare_indic("₹5 लाख तक मुफ़्त इलाज।", "hi", None))
    assert "ಐದು ಲಕ್ಷ ರೂಪಾಯಿ ವರೆಗೆ" in " ".join(T.prepare_indic("₹5 ಲಕ್ಷ ವರೆಗೆ", "kn", None))
    assert "ಐದು ಲಕ್ಷದವರೆಗೆ" in " ".join(T.prepare_indic("₹5 ಲಕ್ಷದವರೆಗೆ", "kn", None))
    assert "ఐదు లక్షల రూపాయలు" in " ".join(T.prepare_indic("₹5 లక్షల వరకు", "te", None))
    assert "पाँच लाख तक" in " ".join(T.prepare_indic("Aapko 5 lakh tak ka ilaaj", "hi", None))
    assert "एक लाख पचास हज़ार" in " ".join(T.prepare_indic("1.5 lakh", "hi", None))
    assert "5 lakh rupees" in " ".join(T.prepare_english("Cover of ₹5 lakh per family."))


def test_number_suffixes_and_numbers_after_letters():
    assert "நூற்று எட்டுக்கு" in " ".join(T.prepare_indic("108-க்கு அழைக்கவும்.", "ta", None))
    assert "నూట ఎనిమిదికి" in " ".join(T.prepare_indic("108కి కాల్ చేయండి.", "te", None))
    kn = " ".join(T.prepare_indic("24x7 vitamin B12 500 mg", "kn", None))
    assert "ಏಳು" in kn and "ಹನ್ನೆರಡು" in kn and "ಮಿಲೀಗ್ರಾಮ್" in kn
    assert not any(ch.isdigit() for ch in kn)


def test_phone_groups_doctor_and_degrees():
    hi = T.prepare_indic("Dr. शर्मा, हेल्पलाइन 1800-180-1104, बुखार 100.4°F", "hi", None)
    assert len(hi) == 1 and hi[0].startswith("डॉक्टर शर्मा")
    assert "एक आठ शून्य शून्य एक आठ शून्य एक एक शून्य चार" in hi[0]
    assert "डिग्री" in hi[0]
    en = " ".join(T.prepare_english("Dr. Rao: helpline 1800-180-1104, fever 100.4°F, 24/7."))
    assert "Doctor Rao" in en and "1 8 0 0 1 8 0 1 1 0 4" in en
    assert "degrees Fahrenheit" in en and "24 by 7" in en
    # dates and ranges are not phone numbers
    assert "दस पंद्रह" in " ".join(T.prepare_indic("10-15 मिनट", "hi", None))


def test_long_text_is_split():
    text = "यह एक लंबा वाक्य है, " * 40
    parts = T.prepare_indic(text, "hi", None)
    assert len(parts) > 1
    assert all(len(p) <= 320 for p in parts)
