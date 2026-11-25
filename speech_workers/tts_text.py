"""Text preparation for the local TTS worker.

The Indic-TTS FastPitch models are character models: each one only knows the
letters of its own script plus a little punctuation. Assistant replies often
contain digits, English words (doctor, PHC, Ayushman Bharat), markdown and
emoji, so this module turns that into something the model can say instead of
silently skipping it:

* digits -> number words in the target language;
* Latin-script words -> a lexicon spelling or a rule-based transliteration
  (Devanagari first, then mapped to Kannada, Tamil or Telugu);
* romanised Hindi (Hinglish) written for language ``hi`` -> Devanagari;
* anything still outside the model vocabulary is dropped.

No function here logs or stores the text.
"""

from __future__ import annotations

import re
import unicodedata

INDIC = ("hi", "kn", "ta", "te")

# ---------------------------------------------------------------------------
# Cleaning shared by every language
# ---------------------------------------------------------------------------

_EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF⬀-⯿️]"
)
_URL = re.compile(r"(https?://\S+|www\.\S+)")
_MD = re.compile(r"(\*\*|__|`+|^#+\s*|^\s*[-*•]\s+|^\s*\d+[.)]\s+)", re.M)
_SPACE = re.compile(r"[ \t ]+")


def basic_clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = _URL.sub(" ", text)
    # Before sentence splitting: "Dr." is not a sentence end, and fever readings are common.
    text = re.sub(r"\b[Dd]r\.(?=\s|$)", "Doctor", text)
    text = re.sub(r"\s*°\s*[Ff]\b", " degrees Fahrenheit", text)
    text = re.sub(r"\s*°\s*[Cc]\b", " degrees Celsius", text)
    text = text.replace("°", " degrees ")
    text = re.sub(r"\b24\s*[x×/]\s*7\b", "24 by 7", text)
    text = _EMOJI.sub(" ", text)
    text = _MD.sub(" ", text)
    text = text.replace("*", " ").replace("#", " ").replace("_", " ")
    text = re.sub(r"[\[\]{}<>|\\^~=]", " ", text)
    text = re.sub(r"[()]", ", ", text)
    text = text.replace("\r", "\n")
    text = re.sub(r"\n\s*\n+", ".\n", text)
    text = _SPACE.sub(" ", text)
    return text.strip()


# ---------------------------------------------------------------------------
# Sentence splitting
# ---------------------------------------------------------------------------

_SENT_END = re.compile(r"(?<=[.!?।॥])\s+|\n+")
_CLAUSE = re.compile(r"(?<=[,;:])\s+")


def split_sentences(text: str, max_chars: int = 220) -> list[str]:
    parts: list[str] = []
    for sent in _SENT_END.split(text):
        sent = sent.strip()
        if not sent:
            continue
        if len(sent) <= max_chars:
            parts.append(sent)
            continue
        buf = ""
        for clause in _CLAUSE.split(sent):
            if buf and len(buf) + len(clause) + 1 > max_chars:
                parts.append(buf)
                buf = clause
            else:
                buf = f"{buf} {clause}".strip()
            while len(buf) > max_chars * 1.4:
                cut = buf.rfind(" ", 0, max_chars)
                cut = cut if cut > 0 else max_chars
                parts.append(buf[:cut].strip())
                buf = buf[cut:].strip()
        if buf:
            parts.append(buf)
    return [p for p in parts if re.search(r"\w", p)]


# ---------------------------------------------------------------------------
# Numbers
# ---------------------------------------------------------------------------

_HI_0_99 = (
    "शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस "
    "बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस "
    "पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस "
    "अड़तालीस उनचास पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ "
    "तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर "
    "छिहत्तर सतहत्तर अठहत्तर उन्यासी अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी "
    "नवासी नब्बे इक्यानबे बानबे तिरानबे चौरानबे पचानबे छियानबे सत्तानबे अट्ठानबे निन्यानबे"
).split()
assert len(_HI_0_99) == 100


def _hi_words(n: int) -> str:
    if n < 100:
        return _HI_0_99[n]
    for value, word in ((10**7, "करोड़"), (10**5, "लाख"), (1000, "हज़ार"), (100, "सौ")):
        if n >= value:
            head, rest = divmod(n, value)
            out = f"{_hi_words(head)} {word}"
            return f"{out} {_hi_words(rest)}" if rest else out
    return str(n)


_TA_UNITS = "பூஜ்ஜியம் ஒன்று இரண்டு மூன்று நான்கு ஐந்து ஆறு ஏழு எட்டு ஒன்பது".split()
_TA_TEENS = "பத்து பதினொன்று பன்னிரண்டு பதிமூன்று பதினான்கு பதினைந்து பதினாறு பதினேழு பதினெட்டு பத்தொன்பது".split()
_TA_TENS = dict(zip(range(2, 10), "இருபது முப்பது நாற்பது ஐம்பது அறுபது எழுபது எண்பது தொண்ணூறு".split()))
_TA_TENS_P = dict(
    zip(range(2, 10), "இருபத்து முப்பத்து நாற்பத்து ஐம்பத்து அறுபத்து எழுபத்து எண்பத்து தொண்ணூற்று".split())
)
_TA_HUN = dict(
    zip(range(1, 10), "நூறு இருநூறு முந்நூறு நானூறு ஐந்நூறு அறுநூறு எழுநூறு எண்ணூறு தொள்ளாயிரம்".split())
)
_TA_HUN_P = dict(
    zip(
        range(1, 10),
        "நூற்று இருநூற்று முந்நூற்று நானூற்று ஐந்நூற்று அறுநூற்று எழுநூற்று எண்ணூற்று தொள்ளாயிரத்து".split(),
    )
)


def _ta_words(n: int) -> str:
    if n < 10:
        return _TA_UNITS[n]
    if n < 20:
        return _TA_TEENS[n - 10]
    if n < 100:
        t, u = divmod(n, 10)
        return _TA_TENS[t] if u == 0 else f"{_TA_TENS_P[t]} {_TA_UNITS[u]}"
    if n < 1000:
        h, r = divmod(n, 100)
        return _TA_HUN[h] if r == 0 else f"{_TA_HUN_P[h]} {_ta_words(r)}"
    for value, word, prefix in (
        (10**7, "கோடி", "கோடியே"),
        (10**5, "லட்சம்", "லட்சத்து"),
        (1000, "ஆயிரம்", "ஆயிரத்து"),
    ):
        if n >= value:
            head, rest = divmod(n, value)
            lead = ("" if value == 1000 else "ஒரு ") if head == 1 else f"{_ta_words(head)} "
            if rest == 0:
                return f"{lead}{word}"
            return f"{lead}{prefix} {_ta_words(rest)}"
    return str(n)


_KN_UNITS = "ಸೊನ್ನೆ ಒಂದು ಎರಡು ಮೂರು ನಾಲ್ಕು ಐದು ಆರು ಏಳು ಎಂಟು ಒಂಬತ್ತು".split()
_KN_TEENS = "ಹತ್ತು ಹನ್ನೊಂದು ಹನ್ನೆರಡು ಹದಿಮೂರು ಹದಿನಾಲ್ಕು ಹದಿನೈದು ಹದಿನಾರು ಹದಿನೇಳು ಹದಿನೆಂಟು ಹತ್ತೊಂಬತ್ತು".split()
_KN_TENS = dict(zip(range(2, 10), "ಇಪ್ಪತ್ತು ಮೂವತ್ತು ನಲವತ್ತು ಐವತ್ತು ಅರವತ್ತು ಎಪ್ಪತ್ತು ಎಂಬತ್ತು ತೊಂಬತ್ತು".split()))
# Sandhi forms of the unit after a tens stem ending in "ತ್ತ": 21 ಇಪ್ಪತ್ತೊಂದು, 23 ಇಪ್ಪತ್ಮೂರು.
_KN_UNIT_SANDHI = {1: "ೊಂದು", 2: "ೆರಡು", 3: "್ಮೂರು", 4: "್ನಾಲ್ಕು", 5: "ೈದು", 6: "ಾರು", 7: "ೇಳು", 8: "ೆಂಟು", 9: "ೊಂಬತ್ತು"}
_KN_HUN = dict(zip(range(1, 10), "ನೂರು ಇನ್ನೂರು ಮುನ್ನೂರು ನಾನೂರು ಐನೂರು ಆರುನೂರು ಏಳುನೂರು ಎಂಟುನೂರು ಒಂಬೈನೂರು".split()))


def _kn_words(n: int) -> str:
    if n < 10:
        return _KN_UNITS[n]
    if n < 20:
        return _KN_TEENS[n - 10]
    if n < 100:
        t, u = divmod(n, 10)
        if u == 0:
            return _KN_TENS[t]
        stem = _KN_TENS[t][:-1]  # drop the final "ು": ಇಪ್ಪತ್ತು -> ಇಪ್ಪತ್ತ
        if u in (3, 4):
            stem = stem[:-2]  # ಇಪ್ಪತ್ತ -> ಇಪ್ಪತ, then + ್ಮೂರು
        return stem + _KN_UNIT_SANDHI[u]
    if n < 1000:
        h, r = divmod(n, 100)
        return _KN_HUN[h] if r == 0 else f"{_KN_HUN[h][:-1]} {_kn_words(r)}"
    for value, word, joined in ((10**7, "ಕೋಟಿ", "ಕೋಟಿ"), (10**5, "ಲಕ್ಷ", "ಲಕ್ಷದ"), (1000, "ಸಾವಿರ", "ಸಾವಿರದ")):
        if n >= value:
            head, rest = divmod(n, value)
            lead = "" if head == 1 and value == 1000 else f"{_kn_words(head)} "
            return f"{lead}{word}" if rest == 0 else f"{lead}{joined} {_kn_words(rest)}"
    return str(n)


_TE_UNITS = "సున్నా ఒకటి రెండు మూడు నాలుగు ఐదు ఆరు ఏడు ఎనిమిది తొమ్మిది".split()
_TE_TEENS = "పది పదకొండు పన్నెండు పదమూడు పద్నాలుగు పదిహేను పదహారు పదిహేడు పద్దెనిమిది పందొమ్మిది".split()
_TE_TENS = dict(zip(range(2, 10), "ఇరవై ముప్పై నలభై యాభై అరవై డెబ్బై ఎనభై తొంభై".split()))


def _te_words(n: int) -> str:
    if n < 10:
        return _TE_UNITS[n]
    if n < 20:
        return _TE_TEENS[n - 10]
    if n < 100:
        t, u = divmod(n, 10)
        return _TE_TENS[t] if u == 0 else f"{_TE_TENS[t]} {_TE_UNITS[u]}"
    if n < 1000:
        h, r = divmod(n, 100)
        if h == 1:
            return "వంద" if r == 0 else f"నూట {_te_words(r)}"
        return f"{_TE_UNITS[h]} వందలు" if r == 0 else f"{_TE_UNITS[h]} వందల {_te_words(r)}"
    for value, one, many, joined in (
        (10**7, "కోటి", "కోట్లు", "కోట్ల"),
        (10**5, "లక్ష", "లక్షలు", "లక్షల"),
        (1000, "వెయ్యి", "వేలు", "వేల"),
    ):
        if n >= value:
            head, rest = divmod(n, value)
            if head == 1:
                return one if rest == 0 else f"{one} {_te_words(rest)}"
            lead = _te_words(head)
            return f"{lead} {many}" if rest == 0 else f"{lead} {joined} {_te_words(rest)}"
    return str(n)


_DIGITS = {
    "hi": "शून्य एक दो तीन चार पाँच छह सात आठ नौ".split(),
    "kn": "ಸೊನ್ನೆ ಒಂದು ಎರಡು ಮೂರು ನಾಲ್ಕು ಐದು ಆರು ಏಳು ಎಂಟು ಒಂಬತ್ತು".split(),
    "ta": _TA_UNITS,
    "te": "సున్నా ఒకటి రెండు మూడు నాలుగు ఐదు ఆరు ఏడు ఎనిమిది తొమ్మిది".split(),
}
_POINT = {"hi": "दशमलव", "kn": "ಪಾಯಿಂಟ್", "ta": "புள்ளி", "te": "పాయింట్"}
_PERCENT = {"hi": "प्रतिशत", "kn": "ಪರ್ಸೆಂಟ್", "ta": "சதவீதம்", "te": "శాతం"}
_RUPEES = {"hi": "रुपये", "kn": "ರೂಪಾಯಿ", "ta": "ரூபாய்", "te": "రూపాయలు"}
_AND = {"hi": "और", "kn": "ಮತ್ತು", "ta": "மற்றும்", "te": "మరియు"}


def number_words(n: int, lang: str) -> str:
    if lang == "hi":
        return _hi_words(n)
    if lang == "ta":
        return _ta_words(n)
    if lang == "kn":
        return _kn_words(n)
    if lang == "te":
        return _te_words(n)
    return " ".join(_DIGITS[lang][int(d)] for d in str(n))


_INDIC_DIGITS = {}
for _base in (0x0966, 0x0CE6, 0x0BE6, 0x0C66):
    for _i in range(10):
        _INDIC_DIGITS[chr(_base + _i)] = str(_i)
_DIGIT_TRANS = str.maketrans(_INDIC_DIGITS)

# A number may follow letters ("B12", "H1N1", "x7"); only digits/decimal points block it.
_NUM = re.compile(r"(?<![\d.])(\d[\d,]*)(?:\.(\d+))?")
_NATIVE_RANGE = "ऀ-෿"
# Helpline / phone numbers written in groups: "1800-180-1104", "+91 98765 43210".
_PHONE = re.compile(r"(?<![\w.,])\+?\d{2,5}(?:[ \-–]\d{2,5}){1,4}(?![\w.,]?\d)")
# Scale words after a rupee amount: "₹5 लाख" is spoken "पाँच लाख रुपये", not "पाँच रुपये लाख".
_SCALE_WORDS = unicodedata.normalize("NFC", (  # text is NFC too, so nukta letters match
    r"lakhs?|lacs?|crores?|thousand|"
    "लाख|करोड़?|हज़ार|हजार|"
    "ಲಕ್ಷ|ಕೋಟಿ|ಸಾವಿರ|"
    "லட்சம்|லட்சத்து|கோடி|ஆயிரம்|"
    "లక్షలు|లక్షల|లక్ష|కోట్లు|కోట్ల|కోటి|వేలు|వేల|వెయ్యి"
))
_RUPEE_SCALE = re.compile(r"(₹|\bRs\.?|\bINR)\s*(\d[\d,]*(?:\.\d+)?)\s*(" + _SCALE_WORDS + r")([" + _NATIVE_RANGE + r"]*)",
                          re.I)
_LATIN_SCALE = re.compile(r"(?<![\d.])(\d[\d,]*(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|thousand|hazaa?r|hajaa?r)\b", re.I)
_SCALE_VALUE = {"lakh": 10**5, "lakhs": 10**5, "lac": 10**5, "lacs": 10**5, "crore": 10**7, "crores": 10**7,
                "thousand": 1000, "hazar": 1000, "hazaar": 1000, "hajar": 1000, "hajaar": 1000}
_ORDINAL = re.compile(r"(?<![\d.])(\d+)(st|nd|rd|th)\b", re.I)


def _scaled(m: re.Match[str]) -> str:
    value = float(m.group(1).replace(",", "")) * _SCALE_VALUE[m.group(2).lower()]
    return str(int(round(value)))


def expand_numbers(text: str, lang: str) -> str:
    text = text.translate(_DIGIT_TRANS)
    digits = _DIGITS[lang]

    def phone(m: re.Match[str]) -> str:
        raw = re.sub(r"\D", "", m.group(0))
        if len(raw) >= 10 or raw.startswith(("1800", "1860")):
            return " " + " ".join(digits[int(d)] for d in raw) + " "
        return m.group(0)

    text = _PHONE.sub(phone, text)

    def rupee_scale(m: re.Match[str]) -> str:
        # Inflected scale word ("ಲಕ್ಷದವರೆಗೆ"): keep the inflection and leave out the rupee word.
        if m.group(4):
            return f"{m.group(2)} {m.group(3)}{m.group(4)}"
        return f"{m.group(2)} {m.group(3)} {_RUPEES[lang]}"

    text = _RUPEE_SCALE.sub(rupee_scale, text)
    text = re.sub(r"(₹|\bRs\.?|\bINR)\s*(\d[\d,]*(?:\.\d+)?)", lambda m: f"{m.group(2)} {_RUPEES[lang]}", text)
    text = _LATIN_SCALE.sub(_scaled, text)
    text = _ORDINAL.sub(lambda m: {"1": " first", "2": " second", "3": " third"}.get(m.group(1), m.group(1)), text)
    text = re.sub(r"(\d)\s*%", lambda m: f"{m.group(1)} {_PERCENT[lang]}", text)
    text = re.sub(r"(\d)\s*[-–/:]\s*(?=\d)", r"\1 ", text)
    # "108-க்கு" / "108ಗೆ": the case suffix stays on the number word (நூற்று எட்டுக்கு).
    text = re.sub(r"(\d)\s*[-–]\s*(?=[" + _NATIVE_RANGE + "])", r"\1", text)
    text = text.replace("&", f" {_AND[lang]} ")

    def repl(m: re.Match[str]) -> str:
        raw, frac = m.group(1).replace(",", ""), m.group(2)
        if not raw:
            return m.group(0)
        # Phone numbers, PINs and codes are read digit by digit; amounts as words.
        if len(raw) > 9 or (len(raw) > 1 and raw.startswith("0")):
            spoken = " ".join(digits[int(d)] for d in raw)
        else:
            spoken = number_words(int(raw), lang)
        if frac:
            spoken += f" {_POINT[lang]} " + " ".join(digits[int(d)] for d in frac)
        nxt = m.string[m.end():m.end() + 1]
        glued = bool(nxt) and ("ऀ" <= nxt <= "෿") and not frac
        return f" {spoken}" if glued else f" {spoken} "

    return _NUM.sub(repl, text)


# ---------------------------------------------------------------------------
# Latin script -> Devanagari -> target script
# ---------------------------------------------------------------------------

# Common English words in health replies, spelt as Indian speakers say them.
_EN_LEXICON = {
    "doctor": "डॉक्टर", "doctors": "डॉक्टर्स", "hospital": "हॉस्पिटल", "hospitals": "हॉस्पिटल्स",
    "clinic": "क्लिनिक", "ambulance": "एम्बुलेंस", "emergency": "इमरजेंसी", "medicine": "मेडिसिन",
    "medicines": "मेडिसिन्स", "tablet": "टैबलेट", "tablets": "टैबलेट्स", "injection": "इंजेक्शन",
    "vaccine": "वैक्सीन", "vaccines": "वैक्सीन्स", "test": "टेस्ट", "tests": "टेस्ट्स", "report": "रिपोर्ट",
    "sugar": "शुगर", "diabetes": "डायबिटीज", "fever": "फीवर", "cancer": "कैंसर", "covid": "कोविड",
    "oxygen": "ऑक्सीजन", "scheme": "स्कीम", "schemes": "स्कीम्स", "online": "ऑनलाइन", "app": "ऐप",
    "mobile": "मोबाइल", "phone": "फोन", "number": "नंबर", "helpline": "हेल्पलाइन", "hello": "हेलो",
    "please": "प्लीज", "thank": "थैंक", "thanks": "थैंक्स", "you": "यू", "sorry": "सॉरी",
    "health": "हेल्थ", "centre": "सेंटर", "center": "सेंटर", "insurance": "इंश्योरेंस", "policy": "पॉलिसी",
    "free": "फ्री", "treatment": "ट्रीटमेंट", "checkup": "चेकअप", "check": "चेक", "blood": "ब्लड",
    "pressure": "प्रेशर", "heart": "हार्ट", "attack": "अटैक", "stroke": "स्ट्रोक", "scan": "स्कैन",
    "ultrasound": "अल्ट्रासाउंड", "pregnancy": "प्रेगनेंसी", "baby": "बेबी", "vitamin": "विटामिन",
    "paracetamol": "पैरासिटामोल", "google": "गूगल", "whatsapp": "व्हाट्सऐप", "card": "कार्ड",
    "cards": "कार्ड्स", "golden": "गोल्डन", "government": "गवर्नमेंट", "private": "प्राइवेट",
    "district": "डिस्ट्रिक्ट", "pharmacy": "फार्मेसी", "generic": "जेनेरिक", "ayushman": "आयुष्मान",
    "bharat": "भारत", "aadhaar": "आधार", "aadhar": "आधार", "sehatsaathi": "सेहत साथी",
    "sehat": "सेहत", "saathi": "साथी", "yojana": "योजना", "jan": "जन", "aushadhi": "औषधि",
    "kendra": "केंद्र", "pradhan": "प्रधान", "mantri": "मंत्री", "arogya": "आरोग्य", "jay": "जय",
    "janani": "जननी", "suraksha": "सुरक्षा", "mission": "मिशन", "national": "नेशनल", "ok": "ओके",
    "okay": "ओके", "water": "वॉटर", "diet": "डाइट", "exercise": "एक्सरसाइज", "cough": "कफ",
    "cold": "कोल्ड", "pain": "पेन", "headache": "हेडेक", "rest": "रेस्ट", "call": "कॉल", "visit": "विजिट",
    "the": "द", "and": "एंड", "of": "ऑफ", "to": "टू", "for": "फॉर", "is": "इज", "a": "ए", "or": "ऑर",
    "in": "इन", "on": "ऑन", "at": "एट", "your": "योर", "my": "माय", "nearest": "नियरेस्ट",
    "asha": "आशा", "anganwadi": "आंगनवाड़ी", "ors": "ओ आर एस", "e-kyc": "ई केवाईसी", "kyc": "केवाईसी",
    "x-ray": "एक्स रे", "xray": "एक्स रे", "icu": "आई सी यू", "opd": "ओ पी डी", "hiv": "एच आई वी",
    "tb": "टी बी", "bp": "बी पी", "id": "आई डी", "sms": "एस एम एस", "pm-jay": "पी एम जय",
    "pmjay": "पी एम जय", "phc": "पी एच सी", "chc": "सी एच सी", "anm": "ए एन एम", "pin": "पिन",
    "otp": "ओ टी पी", "upi": "यू पी आई",
    "get": "गेट", "give": "गिव", "gives": "गिव्स", "under": "अंडर", "cover": "कवर", "covers": "कवर्स",
    "eligible": "एलिजिबल", "eligibility": "एलिजिबिलिटी", "family": "फैमिली", "apply": "अप्लाई",
    "register": "रजिस्टर", "registration": "रजिस्ट्रेशन", "document": "डॉक्यूमेंट", "documents": "डॉक्यूमेंट्स",
    "camp": "कैंप", "screening": "स्क्रीनिंग", "nurse": "नर्स", "staff": "स्टाफ", "ward": "वार्ड",
    "by": "बाय", "degree": "डिग्री", "degrees": "डिग्री", "fahrenheit": "फ़ारेनहाइट", "celsius": "सेल्सियस",
    "mg": "मिलीग्राम", "ml": "एम एल", "kg": "किलो", "km": "किलोमीटर", "dose": "डोज़", "doses": "डोज़",
    "first": "फर्स्ट", "second": "सेकंड", "third": "थर्ड", "lakh": "लाख", "crore": "करोड़",
    "dr": "डॉक्टर",
}

# Everyday romanised Hindi, used when a Hindi reply arrives in Latin script.
_HINGLISH_LEXICON = {
    "hai": "है", "hain": "हैं", "nahi": "नहीं", "nahin": "नहीं", "mein": "में", "main": "मैं",
    "aap": "आप", "aapko": "आपको", "aapka": "आपका", "aapki": "आपकी", "aapke": "आपके", "kya": "क्या",
    "kaise": "कैसे", "ko": "को", "ki": "की", "ka": "का", "ke": "के", "se": "से", "par": "पर",
    "aur": "और", "bhi": "भी", "ho": "हो", "haan": "हाँ", "ji": "जी", "theek": "ठीक", "thik": "ठीक",
    "bukhar": "बुखार", "bukhaar": "बुखार", "dard": "दर्द", "pet": "पेट", "sir": "सिर",
    "dawai": "दवाई", "dawa": "दवा", "pani": "पानी", "paani": "पानी", "khana": "खाना", "din": "दिन",
    "raat": "रात", "subah": "सुबह", "shaam": "शाम", "roz": "रोज", "zyada": "ज्यादा", "jyada": "ज्यादा",
    "kam": "कम", "jaldi": "जल्दी", "turant": "तुरंत", "paas": "पास", "nazdiki": "नजदीकी",
    "sarkari": "सरकारी", "labh": "लाभ", "laabh": "लाभ", "mil": "मिल", "sakte": "सकते",
    "sakta": "सकता", "sakti": "सकती", "chahiye": "चाहिए", "karein": "करें", "karen": "करें",
    "karo": "करो", "kare": "करे", "kar": "कर", "lein": "लें", "len": "लें", "liye": "लिए", "lie": "लिए",
    "agar": "अगर", "toh": "तो", "to": "तो", "jab": "जब", "tak": "तक", "ek": "एक", "do": "दो",
    "teen": "तीन", "char": "चार", "paanch": "पांच", "saal": "साल", "umar": "उम्र", "umr": "उम्र",
    "bachche": "बच्चे", "bachcha": "बच्चा", "bacche": "बच्चे", "maa": "माँ", "mahila": "महिला",
    "khansi": "खांसी", "khaansi": "खांसी", "sardi": "सर्दी", "zukam": "जुकाम", "ulti": "उल्टी",
    "dast": "दस्त", "kamzori": "कमजोरी", "chakkar": "चक्कर", "saans": "सांस", "seene": "सीने",
    "swasthya": "स्वास्थ्य", "ilaj": "इलाज", "ilaaj": "इलाज", "muft": "मुफ्त", "paisa": "पैसा",
    "paise": "पैसे", "rupaye": "रुपये", "rupees": "रुपये", "namaste": "नमस्ते",
    "dhanyavaad": "धन्यवाद", "dhanyavad": "धन्यवाद", "shukriya": "शुक्रिया", "batao": "बताओ",
    "bataiye": "बताइए", "boliye": "बोलिए", "suniye": "सुनिए", "apna": "अपना", "apni": "अपनी",
    "apne": "अपने", "yeh": "यह", "ye": "ये", "woh": "वह", "wo": "वो", "is": "इस", "us": "उस",
    "iss": "इस", "uss": "उस", "koi": "कोई", "kuch": "कुछ", "sab": "सब", "sabse": "सबसे",
    "bahut": "बहुत", "accha": "अच्छा", "achha": "अच्छा", "achchha": "अच्छा", "kripya": "कृपया",
    "hota": "होता", "hoti": "होती", "hote": "होते", "raha": "रहा", "rahi": "रही", "rahe": "रहे",
    "gaya": "गया", "gayi": "गई", "hua": "हुआ", "hui": "हुई", "tha": "था", "thi": "थी", "the": "थे",
    "mujhe": "मुझे", "mera": "मेरा", "meri": "मेरी", "mere": "मेरे", "tum": "तुम", "unka": "उनका",
    "unki": "उनकी", "unke": "उनके", "kab": "कब", "kahan": "कहाँ", "kyun": "क्यों", "kyon": "क्यों",
    "kaun": "कौन", "kitna": "कितना", "kitni": "कितनी", "kitne": "कितने", "pehle": "पहले",
    "baad": "बाद", "abhi": "अभी", "ghar": "घर", "gaon": "गाँव", "jaana": "जाना", "jana": "जाना",
    "jaayein": "जाएं", "jayen": "जाएं", "jaye": "जाए", "milein": "मिलें", "mile": "मिले",
    "milega": "मिलेगा", "milta": "मिलता", "dikhayein": "दिखाएं", "dikhaye": "दिखाए",
    "karwayein": "करवाएं", "karwaye": "करवाए", "lagta": "लगता", "lagti": "लगती", "lag": "लग",
    "jaankari": "जानकारी", "jankari": "जानकारी", "madad": "मदद", "sawal": "सवाल", "jawab": "जवाब",
    "upchar": "उपचार", "aspatal": "अस्पताल", "haath": "हाथ", "sabun": "साबुन", "dhoyen": "धोएं",
    "dhoein": "धोएं", "khane": "खाने", "peeyen": "पिएं", "piyen": "पिएं", "garam": "गरम", "thanda": "ठंडा",
    "lakh": "लाख", "lac": "लाख", "crore": "करोड़", "hazaar": "हज़ार", "hazar": "हज़ार", "rupay": "रुपये",
}

_LETTERS = {
    "a": "ए", "b": "बी", "c": "सी", "d": "डी", "e": "ई", "f": "एफ", "g": "जी", "h": "एच", "i": "आई",
    "j": "जे", "k": "के", "l": "एल", "m": "एम", "n": "एन", "o": "ओ", "p": "पी", "q": "क्यू", "r": "आर",
    "s": "एस", "t": "टी", "u": "यू", "v": "वी", "w": "डब्ल्यू", "x": "एक्स", "y": "वाई", "z": "जेड",
}

_VIRAMA = "्"
_MATRA = {"a": "", "aa": "ा", "i": "ि", "ii": "ी", "u": "ु", "uu": "ू", "e": "े", "ai": "ै", "o": "ो",
          "au": "ौ", "ae": "ै", "aw": "ॉ", "ar": "ा"}
_IND_VOWEL = {"a": "अ", "aa": "आ", "i": "इ", "ii": "ई", "u": "उ", "uu": "ऊ", "e": "ए", "ai": "ऐ", "o": "ओ",
              "au": "औ", "ae": "ऐ", "aw": "ऑ", "ar": "आ"}

_CONS_HINGLISH = [
    ("chh", "छ"), ("ksh", "क्ष"), ("sh", "श"), ("ch", "च"), ("kh", "ख"), ("gh", "घ"), ("jh", "झ"),
    ("th", "थ"), ("dh", "ध"), ("ph", "फ"), ("bh", "भ"), ("ck", "क"), ("b", "ब"), ("c", "क"), ("d", "द"),
    ("f", "फ"), ("g", "ग"), ("h", "ह"), ("j", "ज"), ("k", "क"), ("l", "ल"), ("m", "म"), ("n", "न"),
    ("p", "प"), ("q", "क"), ("r", "र"), ("s", "स"), ("t", "त"), ("v", "व"), ("w", "व"), ("x", "क्स"),
    ("y", "य"), ("z", "ज"),
]
_CONS_ENGLISH = [
    ("tch", "च"), ("sh", "श"), ("ch", "च"), ("th", "थ"), ("ph", "फ"), ("gh", "ग"), ("ck", "क"), ("qu", "क्व"),
    ("b", "ब"), ("c", "क"), ("d", "ड"), ("f", "फ"), ("g", "ग"), ("h", "ह"), ("j", "ज"), ("k", "क"),
    ("l", "ल"), ("m", "म"), ("n", "न"), ("p", "प"), ("q", "क"), ("r", "र"), ("s", "स"), ("t", "ट"),
    ("v", "व"), ("w", "व"), ("x", "क्स"), ("y", "य"), ("z", "ज"),
]
_VOW_HINGLISH = [("aa", "aa"), ("ee", "ii"), ("ii", "ii"), ("oo", "uu"), ("uu", "uu"), ("ai", "ai"),
                 ("au", "au"), ("a", "a"), ("i", "i"), ("u", "u"), ("e", "e"), ("o", "o")]
_VOW_ENGLISH = [("ee", "ii"), ("ea", "ii"), ("ie", "ii"), ("oo", "uu"), ("ou", "au_"), ("ow", "au_"),
                ("ai", "e"), ("ay", "e"), ("au", "aw"), ("aw", "aw"), ("oi", "oy"), ("oy", "oy"),
                ("a", "a"), ("e", "e"), ("i", "i"), ("o", "aw"), ("u", "u")]


def _tokenize(word: str, english: bool) -> list[tuple[str, str]]:
    """Split a lowercase Latin word into ('C', devanagari) / ('V', vowel-key) units."""
    cons = _CONS_ENGLISH if english else _CONS_HINGLISH
    vows = _VOW_ENGLISH if english else _VOW_HINGLISH
    units: list[tuple[str, str]] = []
    i = 0
    while i < len(word):
        for pat, key in vows:
            if word.startswith(pat, i):
                if english and pat in ("ay",) and i + 2 < len(word) and word[i + 2] in "aeiou":
                    continue
                if key == "au_":
                    units += [("V", "a"), ("V", "u")]
                elif key == "oy":
                    units += [("V", "aw"), ("C", "य")]
                else:
                    units.append(("V", key))
                i += len(pat)
                break
        else:
            for pat, dev in cons:
                if word.startswith(pat, i):
                    if english and pat == "c" and i + 1 < len(word) and word[i + 1] in "eiy":
                        dev = "स"
                    if english and pat == "g" and i + 1 < len(word) and word[i + 1] in "ei":
                        dev = "ज"
                    if pat == "y" and units and units[-1][0] == "C" and (i + 1 == len(word) or word[i + 1] not in "aeiou"):
                        units.append(("V", "ii" if i + 1 == len(word) else "i"))
                    else:
                        units.append(("C", dev))
                    i += len(pat)
                    break
            else:
                i += 1  # apostrophes and other marks
    return units


def _english_adjust(word: str, units: list[tuple[str, str]]) -> list[tuple[str, str]]:
    # Magic e: "line" -> laain, "phone" -> fon, "scheme" -> skiim; drop silent final e.
    if len(word) > 3 and word.endswith("e") and units and units[-1] == ("V", "e") and len(units) >= 3:
        if units[-2][0] == "C" and units[-3][0] == "V":
            prev = units[-3][1]
            units[-3] = ("V", {"a": "e", "i": "ai_", "aw": "o", "u": "uu", "e": "ii"}.get(prev, prev))
            units = units[:-1]
    out: list[tuple[str, str]] = []
    for kind, val in units:
        if kind == "V" and val == "ai_":
            out += [("V", "aa"), ("V", "i")]
        else:
            out.append((kind, val))
    # Final -er / -or / -ar after a consonant cluster sounds like a schwa: doctor, number.
    if len(out) >= 3 and out[-1] == ("C", "र") and out[-2] in (("V", "e"), ("V", "aw"), ("V", "a")):
        out[-2] = ("V", "a")
    # "ar" before a consonant or at the end of a short word: card, car, pharmacy.
    for idx in range(len(out) - 1):
        if out[idx] == ("V", "a") and out[idx + 1] == ("C", "र"):
            nxt = out[idx + 2] if idx + 2 < len(out) else None
            if (nxt is not None and nxt[0] == "C") or (nxt is None and len(word) <= 4):
                out[idx] = ("V", "aa")
    return out


def _render_devanagari(units: list[tuple[str, str]], final_virama: bool, hinglish: bool) -> str:
    out: list[str] = []
    n = len(units)
    for idx, (kind, val) in enumerate(units):
        prev = units[idx - 1] if idx else None
        nxt = units[idx + 1] if idx + 1 < n else None
        if kind == "C":
            out.append(val)
            if nxt is None:
                if final_virama:
                    out.append(_VIRAMA)
            elif nxt[0] == "C":
                out.append(_VIRAMA)
        else:
            key = val
            if hinglish and key == "a" and nxt is None and prev is not None and prev[0] == "C" and n > 1:
                key = "aa"  # dawa -> दवा, kya -> क्या
            if prev is not None and prev[0] == "C":
                out.append(_MATRA.get(key, ""))
            else:
                out.append(_IND_VOWEL.get(key, ""))
    text = "".join(out)
    if hinglish:
        # n before a consonant is usually an anusvara: hindi -> हिंदी.
        text = re.sub("न्(?=[कखगघचछजझटठडढतथदधपफबभ])", "ं", text)
    return text


def latin_word_to_devanagari(word: str, *, hinglish: bool, final_virama: bool) -> str:
    low = word.lower()
    if hinglish and low in _HINGLISH_LEXICON:
        return _HINGLISH_LEXICON[low]
    if low in _EN_LEXICON:
        return _EN_LEXICON[low]
    if word.isupper() and 1 < len(word) <= 5 and word.isalpha():
        return " ".join(_LETTERS[c] for c in low)
    if len(word) == 1:
        return _LETTERS.get(low, "")
    if len(low) <= 4 and low.isalpha() and not re.search(r"[aeiouy]", low):
        return " ".join(_LETTERS[c] for c in low if c in _LETTERS)  # "hrs", "ph": no vowel to say
    english = not hinglish
    units = _tokenize(low, english)
    if english:
        units = _english_adjust(low, units)
    return _render_devanagari(units, final_virama, hinglish)


# Devanagari -> Kannada / Telugu use the shared ISCII layout (fixed offset).
_OFFSET = {"kn": 0x0C80 - 0x0900, "te": 0x0C00 - 0x0900}
_SHORT_EO = {"kn": ("ೆ", "ೊ", "ಎ", "ಒ"), "te": ("ె", "ొ", "ఎ", "ఒ"), "ta": ("ெ", "ொ", "எ", "ஒ")}
_LONG_EO = {"kn": ("ೇ", "ೋ", "ಏ", "ಓ"), "te": ("ే", "ో", "ఏ", "ఓ"), "ta": ("ே", "ோ", "ஏ", "ஓ")}

# Lexicon keys that are Indian words (scheme and place names), not English loans: their
# e/o are long in Kannada, Tamil and Telugu (ಯೋಜನೆ, ಆರೋಗ್ಯ, ಕೇಂದ್ರ), while English loans
# such as "test" or "helpline" take the short vowel (ಟೆಸ್ಟ್, ಹೆಲ್ಪ್ಲೈನ್).
_INDIC_ORIGIN = {
    "ayushman", "bharat", "aadhaar", "aadhar", "sehatsaathi", "sehat", "saathi", "yojana", "jan",
    "aushadhi", "kendra", "pradhan", "mantri", "arogya", "jay", "janani", "suraksha", "asha", "anganwadi",
}

_TA_MAP = {
    "अ": "அ", "आ": "ஆ", "इ": "இ", "ई": "ஈ", "उ": "உ", "ऊ": "ஊ", "ऋ": "ரி", "ए": "எ", "ऐ": "ஐ", "ओ": "ஒ",
    "औ": "ஔ", "क": "க", "ख": "க", "ग": "க", "घ": "க", "ङ": "ங", "च": "ச", "छ": "ச", "ज": "ஜ", "झ": "ஜ",
    "ञ": "ஞ", "ट": "ட", "ठ": "ட", "ड": "ட", "ढ": "ட", "ण": "ண", "त": "த", "थ": "த", "द": "த", "ध": "த",
    "न": "ன", "प": "ப", "फ": "ப", "ब": "ப", "भ": "ப", "म": "ம", "य": "ய", "र": "ர", "ल": "ல", "ळ": "ள",
    "व": "வ", "श": "ஷ", "ष": "ஷ", "स": "ஸ", "ह": "ஹ", "ा": "ா", "ि": "ி", "ी": "ீ", "ु": "ு", "ू": "ூ",
    "ृ": "்ரு", "े": "ெ", "ै": "ை", "ो": "ொ", "ौ": "ௌ", "्": "்", "ः": "",
}
_NUKTA_BASE = str.maketrans({
    "क़": "क", "ख़": "ख", "ग़": "ग", "ज़": "ज", "ड़": "ड", "ढ़": "ढ", "फ़": "फ",
    "य़": "य", "़": None, "ऑ": "आ", "ॉ": "ा", "ऍ": "ए", "ॅ": "े",
})


def devanagari_to(text: str, lang: str, long_vowels: bool = False) -> str:
    """Map transliterated loanwords from Devanagari to Kannada, Tamil or Telugu.

    ``long_vowels`` keeps Hindi's long e/o (Indian words); otherwise they become the short
    vowels English loanwords use in the Dravidian scripts.
    """
    if lang == "hi":
        return text
    text = unicodedata.normalize("NFD", text).translate(_NUKTA_BASE)
    # Hindi drops the final schwa (डॉक्टर = doctor); other scripts need an explicit
    # virama. Indian words ending in a conjunct keep the vowel (केंद्र, आरोग्य); English
    # loans never do (टेस्ट = test, रिपोर्ट = report).
    if long_vowels:
        text = re.sub(r"(?<=\S)(?<!्)([क-ह])(?=$|\s)", r"\1्", text)
    else:
        text = re.sub(r"(?<=\S)([क-ह])(?=$|\s)", r"\1्", text)
    e_m, o_m, e_i, o_i = (_LONG_EO if long_vowels else _SHORT_EO)[lang]
    out: list[str] = []
    for idx, ch in enumerate(text):
        if ch == "े":
            out.append(e_m)
        elif ch == "ो":
            out.append(o_m)
        elif ch == "ए":
            out.append(e_i)
        elif ch == "ओ":
            out.append(o_i)
        elif lang == "ta":
            if ch == "ं":
                nxt = text[idx + 1] if idx + 1 < len(text) else ""
                out.append("ம்" if nxt in "पफबभम" else "ன்")
            elif ch == "न" and (idx == 0 or not ("ऀ" <= text[idx - 1] <= "ॿ")):
                out.append("ந")
            else:
                out.append(_TA_MAP.get(ch, ch if not ("ऀ" <= ch <= "ॿ") else ""))
        elif "ऀ" <= ch <= "ॿ":
            out.append(chr(ord(ch) + _OFFSET[lang]))
        else:
            out.append(ch)
    return "".join(out)


_LATIN_WORD = re.compile(r"[A-Za-z][A-Za-z'\-]*")
_LATIN_CHAR = re.compile(r"[A-Za-z]")
_NATIVE_CHAR = re.compile(r"[ऀ-෿]")


def latin_to_native(text: str, lang: str) -> str:
    latin = len(_LATIN_CHAR.findall(text))
    native = len(_NATIVE_CHAR.findall(text))
    hinglish = lang == "hi" and latin > 0 and latin >= 2 * native
    final_virama = lang != "hi"

    def repl(m: re.Match[str]) -> str:
        word = m.group(0)
        pieces = []
        for piece in re.split(r"-", word):
            if piece:
                dev = latin_word_to_devanagari(piece, hinglish=hinglish, final_virama=final_virama)
                pieces.append(devanagari_to(dev, lang, long_vowels=piece.lower() in _INDIC_ORIGIN))
        whole = word.lower()
        if "-" in whole and whole in _EN_LEXICON:  # e-kyc, x-ray, pm-jay
            return devanagari_to(_EN_LEXICON[whole], lang)
        return " ".join(pieces)

    return _LATIN_WORD.sub(repl, text)


# ---------------------------------------------------------------------------
# Public entry points
# ---------------------------------------------------------------------------

def _tidy(sent: str) -> str:
    sent = _SPACE.sub(" ", sent)
    sent = re.sub(r"\s+([,.!?;:])", r"\1", sent)
    sent = re.sub(r"([,;:])(?:\s*[,;:])+", r"\1", sent)
    sent = re.sub(r"[,;:]\s*([.!?])", r"\1", sent)
    return sent.strip(" ,;:-")


def prepare_indic(text: str, lang: str, vocab: set[str] | None) -> list[str]:
    """Return speakable sentences for an Indic-TTS character model."""
    text = basic_clean(text)
    text = expand_numbers(text, lang)
    text = latin_to_native(text, lang)
    if vocab is not None and "।" not in vocab:
        text = text.replace("।", ".").replace("॥", ".")
    text = text.replace("​", "")
    sentences = []
    for sent in split_sentences(text):
        if vocab is not None:
            sent = "".join(ch if (ch in vocab or ch == " ") else " " for ch in sent)
        sent = _tidy(sent)
        if re.search(r"[ऀ-෿]", sent):
            if not re.search(r"[.!?।]$", sent):
                sent += "."
            sentences.append(sent)
    return sentences


_NON_LATIN_LETTER = re.compile(r"[^\x00-\x7FÀ-ɏ‘’“”–—…₹]")


def _en_words(n: int) -> str:
    """Indian-English number words: 5,00,000 -> five lakh."""
    if n >= 10**7:
        head, rest = divmod(n, 10**7)
        return f"{_en_words(head)} crore" + (f" {_en_words(rest)}" if rest else "")
    if n >= 10**5:
        head, rest = divmod(n, 10**5)
        return f"{_en_words(head)} lakh" + (f" {_en_words(rest)}" if rest else "")
    if n >= 1000:
        head, rest = divmod(n, 1000)
        return f"{_en_words(head)} thousand" + (f" {_en_words(rest)}" if rest else "")
    if n >= 100:
        head, rest = divmod(n, 100)
        return f"{_EN_UNITS[head]} hundred" + (f" {_en_words(rest)}" if rest else "")
    if n < 20:
        return _EN_UNITS[n]
    tens, unit = divmod(n, 10)
    return _EN_TENS[tens] + (f" {_EN_UNITS[unit]}" if unit else "")


_EN_UNITS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
             "fifteen sixteen seventeen eighteen nineteen").split()
_EN_TENS = dict(zip(range(2, 10), "twenty thirty forty fifty sixty seventy eighty ninety".split()))


def _en_number(m: re.Match[str]) -> str:
    raw = m.group(0)
    digits = raw.replace(",", "")
    if len(digits) >= 10 or (len(digits) > 1 and digits.startswith("0")):
        return " ".join(digits)  # phone numbers and codes, digit by digit
    if re.fullmatch(r"\d{1,2}(,\d{2})+,\d{3}", raw) or int(digits) >= 10**5:
        return _en_words(int(digits))
    return raw


def _en_phone(m: re.Match[str]) -> str:
    raw = re.sub(r"\D", "", m.group(0))
    if len(raw) >= 10 or raw.startswith(("1800", "1860")):
        return " " + " ".join(raw) + " "
    return m.group(0)


def prepare_english(text: str) -> list[str]:
    text = basic_clean(text)
    text = text.translate(_DIGIT_TRANS)
    text = _PHONE.sub(_en_phone, text)  # 1800-180-1104 -> 1 8 0 0 1 8 0 1 1 0 4
    text = re.sub(r"(₹|\bRs\.?|\bINR)\s*(\d[\d,]*(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|thousand)\b", r"\2 \3 rupees",
                  text, flags=re.I)
    text = re.sub(r"(₹|\bRs\.?|\bINR)\s*(\d[\d,]*(?:\.\d+)?)", r"\2 rupees", text)
    text = re.sub(r"(\d)\s*mg\b", r"\1 milligrams", text)
    text = re.sub(r"(\d)\s*ml\b", r"\1 millilitres", text)
    text = re.sub(r"(?<![\w.])\d[\d,]*\d(?![\w.]\d)", _en_number, text)
    text = re.sub(r"\bSehatSaathi\b", "Sehat Saathi", text, flags=re.I)
    text = re.sub(r"\bPM-?JAY\b", "P M JAY", text)
    text = re.sub(r"\b(PHC|CHC|ANM|ASHA|ORS|OPD|ICU|HIV|TB|BP|OTP|UPI)\b", lambda m: " ".join(m.group(1)) if m.group(1) != "ASHA" else "Asha", text)
    text = _NON_LATIN_LETTER.sub(" ", text)
    text = _SPACE.sub(" ", text).strip()
    return split_sentences(text, max_chars=300)
