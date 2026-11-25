"""Text helpers shared by intents, retrieval, safety and speech.

Unicode-aware normalisation and tokenisation (Indic vowel signs are kept
inside words), spoken-style clean-up, a streaming sentence splitter that
understands Indic danda punctuation, and number-to-words for local TTS.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterator

# Punctuation and symbols that separate tokens. Combining marks (matras,
# virama, anusvara) are deliberately NOT here so Indic words stay whole.
_SPLIT_RE = re.compile(
    r"[\s\.,;:!\?\"'`()\[\]{}<>/\\|।॥\-–—…“”‘’*#_=+~^@&%$₹©®™•·]+"
)
_ZERO_WIDTH_RE = re.compile("[​‌‍﻿]")
_EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F900-\U0001F9FF\U00002B00-\U00002BFF️]"
)


def normalize(text: str) -> str:
    """NFC, lower-case, strip zero-width joiners, collapse whitespace."""
    text = unicodedata.normalize("NFC", text or "")
    text = _ZERO_WIDTH_RE.sub("", text)
    text = text.lower()
    return re.sub(r"\s+", " ", text).strip()


def tokenize(text: str) -> list[str]:
    return [tok for tok in _SPLIT_RE.split(normalize(text)) if tok]


def plain(text: str) -> str:
    """Normalised text with punctuation turned into single spaces (for phrase matching)."""
    return " ".join(tokenize(text))


_VIRAMAS = "्್்్"


def stem_phrase(phrase: str) -> str:
    """Drop a trailing virama so Indic stems also match inflected forms
    (தமிழ் matches தமிழில், ஆம்புலன்ஸ் matches ஆம்புலன்ஸை)."""
    return phrase[:-1] if len(phrase) > 2 and phrase[-1] in _VIRAMAS else phrase


def is_latin_word(token: str) -> bool:
    return bool(token) and all(("a" <= ch <= "z") or ch.isdigit() or ch == "'" for ch in token)


STOPWORDS = set(
    """a an the is are am was were be been i my me we our you your it its this that these those what whats how do
    does did to for of in on at by and or can could should would will with have has had please tell about there any
    get got from as if so not no yes some much many very also just than then them they he she his her him who whom
    which when where why
    hai hain ho hona tha thi the kya ke ki ka ko me mein mai se aur karu karun kare karen karna kaise mujhe mera
    meri mere raha rahi rahe bhi to toh ye yeh woh wo kuch koi liye par pe hum hamara hamare
    है हैं हो था थी थे क्या के की का को में से और करूँ करूं करें करना कैसे मुझे मेरा मेरी मेरे रहा रही रहे भी तो
    यह ये वह वो कुछ कोई लिए पर हम हमारे हमारा
    ಏನು ಹೇಗೆ ಇದೆ ನನಗೆ ನನ್ನ ಮಾಡಬೇಕು ಏನಾದರೂ ಮತ್ತು ಈ ಆ ಇದು ಅದು ಬಗ್ಗೆ ಮಾಡಲಿ
    என்ன எப்படி எனக்கு என் இருக்கு இருக்கிறது செய்ய வேண்டும் மற்றும் இந்த அந்த இது அது பற்றி செய்வது
    ఏమిటి ఏం ఎలా నాకు నా ఉంది చేయాలి మరియు ఈ ఆ ఇది అది గురించి""".split()
)


def search_tokens(text: str) -> list[str]:
    """Tokens for BM25: words plus a short prefix for long words (cheap stemming)."""
    out: list[str] = []
    for tok in tokenize(text):
        if (len(tok) < 2 and not tok.isdigit()) or tok in STOPWORDS:
            continue
        if is_latin_word(tok):
            if len(tok) > 4 and tok.endswith("s"):
                tok = tok[:-1]
            out.append(tok)
            if len(tok) >= 7:
                out.append("~" + tok[:6])
        else:
            out.append(tok)
            if len(tok) >= 5:
                out.append("~" + tok[:4])
    return out


def clean_for_speech(text: str) -> str:
    """Remove markdown, emojis and list markers so the text reads well aloud."""
    text = unicodedata.normalize("NFC", text or "")
    text = _EMOJI_RE.sub("", text)
    text = re.sub(r"\[(\d+(,\s*\d+)*)\]", "", text)  # [1] style citations
    text = re.sub(r"[*_#`>|~]+", "", text)
    text = re.sub(r"(?m)^\s*(?:[-•]|\d+[.)])\s+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def clean_token(text: str) -> str:
    """Per-token clean-up that is safe across token boundaries."""
    return _EMOJI_RE.sub("", text.replace("**", "").replace("*", "").replace("#", ""))


THINK_OPEN = "<think>"
THINK_CLOSE = "</think>"


def strip_think(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    if THINK_OPEN in text:  # unterminated block
        text = text.split(THINK_OPEN, 1)[0]
    return text


class ThinkFilter:
    """Streaming filter that drops <think>...</think> blocks split across chunks."""

    def __init__(self) -> None:
        self._buf = ""
        self._inside = False

    def feed(self, chunk: str) -> str:
        self._buf += chunk
        out: list[str] = []
        while self._buf:
            if self._inside:
                end = self._buf.find(THINK_CLOSE)
                if end < 0:
                    # keep a tail in case the closing tag is split
                    self._buf = self._buf[-(len(THINK_CLOSE) - 1):]
                    return "".join(out)
                self._buf = self._buf[end + len(THINK_CLOSE):]
                self._inside = False
                continue
            start = self._buf.find(THINK_OPEN)
            if start >= 0:
                out.append(self._buf[:start])
                self._buf = self._buf[start + len(THINK_OPEN):]
                self._inside = True
                continue
            # hold back a possible partial "<think" at the end
            hold = 0
            for size in range(min(len(THINK_OPEN) - 1, len(self._buf)), 0, -1):
                if THINK_OPEN.startswith(self._buf[-size:]):
                    hold = size
                    break
            out.append(self._buf[: len(self._buf) - hold])
            self._buf = self._buf[len(self._buf) - hold:]
            break
        return "".join(out)

    def flush(self) -> str:
        rest = "" if self._inside else self._buf
        self._buf = ""
        return rest


# ---------------------------------------------------------------- sentences

_TERMINATORS = ".?!।॥\n"
_ABBREVIATIONS = {"dr", "mr", "mrs", "ms", "st", "no", "vs", "etc", "e.g", "i.e", "rs",
                  "रु", "रू", "डॉ", "ರೂ", "ಡಾ", "ரூ", "రూ", "డా"}
MIN_SENTENCE_CHARS = 25
MAX_SENTENCE_CHARS = 220


def _is_boundary(text: str, i: int) -> bool:
    ch = text[i]
    if ch not in _TERMINATORS:
        return False
    if ch == ".":
        prev = text[i - 1] if i > 0 else ""
        nxt = text[i + 1] if i + 1 < len(text) else None
        if nxt is None:
            return False  # might be a decimal or abbreviation still streaming
        if prev.isdigit() and nxt.isdigit():
            return False  # 38.5
        if not nxt.isspace() and nxt not in "\"')”’":
            return False  # e.g. "www.site" or "Dr.X"
        # Short abbreviations such as "Dr.", "Rs. 500" or "रु. 500" / "రూ. 10" (Indic vowel signs are not \w)
        word = re.search(r"(\S+)$", text[:i])
        if word and word.group(1).lstrip("(\"'“‘").lower() in _ABBREVIATIONS:
            return False
    if ch in "?!" and i + 1 >= len(text):
        return True
    return True


def _cap_pieces(sentence: str, cap: int = MAX_SENTENCE_CHARS) -> list[str]:
    sentence = sentence.strip()
    if len(sentence) <= cap:
        return [sentence] if sentence else []
    pieces: list[str] = []
    rest = sentence
    while len(rest) > cap:
        window = rest[:cap]
        cut = max(window.rfind(", "), window.rfind("، "), window.rfind("; "))
        if cut < cap // 3:
            cut = window.rfind(" ")
        if cut < cap // 3:
            cut = cap
        else:
            cut += 1
        pieces.append(rest[:cut].strip())
        rest = rest[cut:].strip()
    if rest:
        pieces.append(rest)
    return pieces


class SentenceStreamer:
    """Feed streamed text; yields speakable sentences as soon as they complete."""

    # The first spoken chunk may end at a clause break (", " or "; ") once it is this long, so
    # the voice can start before a long first sentence finishes generating.
    FIRST_CLAUSE_MIN = 30

    def __init__(self, min_chars: int = MIN_SENTENCE_CHARS, max_chars: int = MAX_SENTENCE_CHARS,
                 early_first_clause: bool = True) -> None:
        self.min_chars = min_chars
        self.max_chars = max_chars
        self._buf = ""
        self._pending = ""  # short fragment waiting to be merged
        self._started = not early_first_clause

    def _emit(self, sentence: str) -> Iterator[str]:
        sentence = sentence.strip()
        if not sentence:
            return
        merged = f"{self._pending} {sentence}".strip() if self._pending else sentence
        if len(merged) < self.min_chars:
            self._pending = merged
            return
        self._pending = ""
        yield from _cap_pieces(merged, self.max_chars)

    def feed(self, chunk: str) -> list[str]:
        self._buf += chunk
        out: list[str] = []
        start = 0
        i = 0
        while i < len(self._buf):
            if _is_boundary(self._buf, i):
                j = i + 1
                while j < len(self._buf) and self._buf[j] in _TERMINATORS.replace("\n", "") + "\"')”’":
                    j += 1
                out.extend(self._emit(self._buf[start:j]))
                start = j
                i = j
                continue
            i += 1
        self._buf = self._buf[start:]
        if not out and not self._started and not self._pending:
            m = re.search(r"[,;،](?=\s)", self._buf[self.FIRST_CLAUSE_MIN:])
            if m:
                cut = self.FIRST_CLAUSE_MIN + m.end()
                out.extend(self._emit(self._buf[:cut]))
                self._buf = self._buf[cut:].lstrip()
        if out:
            self._started = True
        if len(self._buf) > self.max_chars * 1.5:
            pieces = _cap_pieces(self._buf, self.max_chars)
            for piece in pieces[:-1]:
                out.extend(self._emit(piece))
            self._buf = pieces[-1] if pieces else ""
        return out

    def flush(self) -> list[str]:
        tail = self._buf.strip()
        self._buf = ""
        out: list[str] = []
        if tail:
            merged = f"{self._pending} {tail}".strip() if self._pending else tail
            self._pending = ""
            out.extend(_cap_pieces(merged, self.max_chars))
        elif self._pending:
            out.extend(_cap_pieces(self._pending, self.max_chars))
            self._pending = ""
        return out


def split_sentences(text: str, min_chars: int = MIN_SENTENCE_CHARS, max_chars: int = MAX_SENTENCE_CHARS) -> list[str]:
    streamer = SentenceStreamer(min_chars=min_chars, max_chars=max_chars)
    return streamer.feed(text) + streamer.flush()


# ---------------------------------------------------------------- numbers

_DIGITS = {
    "en": "zero one two three four five six seven eight nine".split(),
    "hi": "शून्य एक दो तीन चार पाँच छह सात आठ नौ".split(),
    "kn": "ಸೊನ್ನೆ ಒಂದು ಎರಡು ಮೂರು ನಾಲ್ಕು ಐದು ಆರು ಏಳು ಎಂಟು ಒಂಬತ್ತು".split(),
    "ta": "பூஜ்ஜியம் ஒன்று இரண்டு மூன்று நான்கு ஐந்து ஆறு ஏழு எட்டு ஒன்பது".split(),
    "te": "సున్నా ఒకటి రెండు మూడు నాలుగు ఐదు ఆరు ఏడు ఎనిమిది తొమ్మిది".split(),
}

_HI_0_99 = (
    "शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस "
    "बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस "
    "पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस "
    "अड़तालीस उनचास पचास इक्यावन बावन तिरेपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ तिरसठ "
    "चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर "
    "अठहत्तर उन्यासी अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानबे "
    "बानबे तिरानबे चौरानबे पचानबे छियानबे सत्तानबे अट्ठानबे निन्यानबे"
).split()

_TEENS = {
    "kn": "ಹತ್ತು ಹನ್ನೊಂದು ಹನ್ನೆರಡು ಹದಿಮೂರು ಹದಿನಾಲ್ಕು ಹದಿನೈದು ಹದಿನಾರು ಹದಿನೇಳು ಹದಿನೆಂಟು ಹತ್ತೊಂಬತ್ತು".split(),
    "ta": "பத்து பதினொன்று பன்னிரண்டு பதின்மூன்று பதினான்கு பதினைந்து பதினாறு பதினேழு பதினெட்டு பத்தொன்பது".split(),
    "te": "పది పదకొండు పన్నెండు పదమూడు పద్నాలుగు పదిహేను పదహారు పదిహేడు పద్దెనిమిది పందొమ్మిది".split(),
}
_TENS = {  # 20..90
    "kn": "ಇಪ್ಪತ್ತು ಮೂವತ್ತು ನಲವತ್ತು ಐವತ್ತು ಅರವತ್ತು ಎಪ್ಪತ್ತು ಎಂಬತ್ತು ತೊಂಬತ್ತು".split(),
    "ta": "இருபது முப்பது நாற்பது ஐம்பது அறுபது எழுபது எண்பது தொண்ணூறு".split(),
    "te": "ఇరవై ముప్పై నలభై యాభై అరవై డెబ్బై ఎనభై తొంభై".split(),
}
_TA_TENS_PREFIX = "இருபத்தி முப்பத்தி நாற்பத்தி ஐம்பத்தி அறுபத்தி எழுபத்தி எண்பத்தி தொண்ணூற்றி".split()

_EN_ONES = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen"
).split()
_EN_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()

_POINT = {"en": "point", "hi": "दशमलव", "kn": "ಪಾಯಿಂಟ್", "ta": "புள்ளி", "te": "పాయింట్"}
_PERCENT = {"en": "percent", "hi": "प्रतिशत", "kn": "ಶೇಕಡಾ", "ta": "சதவீதம்", "te": "శాతం"}
_RUPEES = {"en": "rupees", "hi": "रुपये", "kn": "ರೂಪಾಯಿ", "ta": "ரூபாய்", "te": "రూపాయలు"}


def _en_words(n: int) -> str:
    if n < 20:
        return _EN_ONES[n]
    if n < 100:
        tens, ones = divmod(n, 10)
        return _EN_TENS[tens - 2] + ("" if ones == 0 else " " + _EN_ONES[ones])
    if n < 1000:
        hundreds, rest = divmod(n, 100)
        return _EN_ONES[hundreds] + " hundred" + ("" if rest == 0 else " " + _en_words(rest))
    for size, word in ((10_000_000, "crore"), (100_000, "lakh"), (1000, "thousand")):
        if n >= size:
            big, rest = divmod(n, size)
            return _en_words(big) + " " + word + ("" if rest == 0 else " " + _en_words(rest))
    return str(n)


def _hi_words(n: int) -> str:
    if n < 100:
        return _HI_0_99[n]
    for size, word in ((10_000_000, "करोड़"), (100_000, "लाख"), (1000, "हज़ार"), (100, "सौ")):
        if n >= size:
            big, rest = divmod(n, size)
            return _hi_words(big) + " " + word + ("" if rest == 0 else " " + _hi_words(rest))
    return str(n)


def _dravidian_words(n: int, lang: str) -> str | None:
    if n < 10:
        return _DIGITS[lang][n]
    if n < 20:
        return _TEENS[lang][n - 10]
    if n < 100:
        tens, ones = divmod(n, 10)
        if ones == 0:
            return _TENS[lang][tens - 2]
        if lang == "ta":
            return _TA_TENS_PREFIX[tens - 2] + " " + _DIGITS[lang][ones]
        return _TENS[lang][tens - 2] + " " + _DIGITS[lang][ones]
    return None


def number_to_words(number: str, lang: str) -> str:
    """Spell a run of digits in the language. Helpline-like numbers are read digit by digit."""
    lang = lang if lang in _DIGITS else "en"
    digits = number.replace(",", "")
    if not digits.isdigit():
        return number
    n = int(digits)
    digit_by_digit = " ".join(_DIGITS[lang][int(d)] for d in digits)
    # helplines (102, 104, 108, 112, 1098, 14416...) and long numbers: digit by digit
    if (len(digits) >= 3 and digits.startswith("1") and len(digits) <= 5 and n % 100 != 0) or len(digits) > 9:
        return digit_by_digit
    if digits.startswith("0") and len(digits) > 1:
        return digit_by_digit
    if lang == "en":
        return _en_words(n)
    if lang == "hi":
        return _hi_words(n)
    words = _dravidian_words(n, lang)
    return words if words is not None else digit_by_digit


def spell_numbers(text: str, lang: str) -> str:
    """Replace digits, ₹ and % with words so character-level TTS can say them."""
    lang = lang if lang in _DIGITS else "en"
    text = re.sub(r"₹\s?(\d[\d,]*)", lambda m: f"{m.group(1)} {_RUPEES[lang]}", text)
    text = re.sub(r"(?i)\brs\.?\s?(\d[\d,]*)", lambda m: f"{m.group(1)} {_RUPEES[lang]}", text)
    text = re.sub(r"(\d)\s?%", lambda m: f"{m.group(1)} {_PERCENT[lang]}", text)
    text = re.sub(
        r"(\d+)\.(\d+)",
        lambda m: f"{number_to_words(m.group(1), lang)} {_POINT[lang]} "
        + " ".join(_DIGITS[lang][int(d)] for d in m.group(2)),
        text,
    )
    text = re.sub(r"\d{1,3}(?:,\d{2,3})+|\d+", lambda m: " " + number_to_words(m.group(0), lang) + " ", text)
    text = re.sub(r"(?<=\S)\s*-\s*(?=\S)", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------- scripts

SCRIPT_RANGES = {
    "hi": (0x0900, 0x097F),
    "kn": (0x0C80, 0x0CFF),
    "ta": (0x0B80, 0x0BFF),
    "te": (0x0C00, 0x0C7F),
}


def script_of_char(ch: str) -> str | None:
    cp = ord(ch)
    if ("a" <= ch.lower() <= "z"):
        return "en"
    for lang, (lo, hi) in SCRIPT_RANGES.items():
        if lo <= cp <= hi:
            return lang
    return None


def script_runs(text: str, default: str) -> list[tuple[str, str]]:
    """Split text into (script, chunk) runs. Neutral characters join the current run."""
    runs: list[tuple[str, str]] = []
    current = None
    buf: list[str] = []
    for ch in text:
        script = script_of_char(ch)
        if script is None or script == current or current is None:
            if current is None and script is not None:
                current = script
            buf.append(ch)
            continue
        runs.append((current, "".join(buf)))
        current = script
        buf = [ch]
    if buf:
        runs.append((current or default, "".join(buf)))
    # merge runs that are only punctuation/space into neighbours
    merged: list[tuple[str, str]] = []
    for script, chunk in runs:
        if merged and (not chunk.strip() or merged[-1][0] == script):
            merged[-1] = (merged[-1][0], merged[-1][1] + chunk)
        else:
            merged.append((script, chunk))
    return [(s, c) for s, c in merged if c.strip()]


def dominant_script(text: str) -> str | None:
    counts: dict[str, int] = {}
    for ch in text:
        script = script_of_char(ch)
        if script:
            counts[script] = counts.get(script, 0) + 1
    return max(counts, key=counts.get) if counts else None


# ---------------------------------------------------------------- stray scripts in an answer
# The LLM sometimes drops a Hindi word (e.g. "कूलर") into a Kannada, Tamil or Telugu answer, or even a few
# Japanese kana. The Indic Unicode blocks (U+0900-U+0DFF, 128 code points each) share one layout, so a
# stray letter from another Indic script maps on its own into the answer's script; letters from unrelated
# scripts are dropped. Every character is handled on its own (no state), which keeps this safe across
# streamed chunk boundaries. Tamil has fewer letters, so it goes through Devanagari and a small table.

_INDIC_BASE = {"hi": 0x0900, "kn": 0x0C80, "ta": 0x0B80, "te": 0x0C00}
_INDIC_DROP = {0x01, 0x03, 0x3C, 0x45, 0x49}  # candrabindu, visarga, nukta, candra e/o (block offsets)
_TA_FROM_DEVA = {
    **dict(zip("अआइईउऊएऐओऔऋ", ["அ", "ஆ", "இ", "ஈ", "உ", "ஊ", "ஏ", "ஐ", "ஓ", "ஔ", "ரு"])),
    **dict(zip("ािीुूेैोौृ्", ["ா", "ி", "ீ", "ு", "ூ", "ே", "ை", "ோ", "ௌ", "ு", "்"])),
    "ं": "ம்", "क": "க", "ख": "க", "ग": "க", "घ": "க", "ङ": "ங", "च": "ச", "छ": "ச", "ज": "ஜ", "झ": "ஜ",
    "ञ": "ஞ", "ट": "ட", "ठ": "ட", "ड": "ட", "ढ": "ட", "ण": "ண", "त": "த", "थ": "த", "द": "த", "ध": "த",
    "न": "ந", "प": "ப", "फ": "ப", "ब": "ப", "भ": "ப", "म": "ம", "य": "ய", "र": "ர", "ल": "ல", "ळ": "ள",
    "व": "வ", "श": "ஷ", "ष": "ஷ", "स": "ஸ", "ह": "ஹ",
}
# letters of scripts that never belong in an en/hi/kn/ta/te answer
_FOREIGN_RANGES = (
    (0x0370, 0x03FF), (0x0400, 0x052F), (0x0590, 0x05FF), (0x0600, 0x06FF), (0x0750, 0x077F),
    (0x0E00, 0x0EFF), (0x1100, 0x11FF), (0x3040, 0x30FF), (0x3130, 0x318F), (0x3400, 0x4DBF),
    (0x4E00, 0x9FFF), (0xAC00, 0xD7AF),
)


def _is_assigned(ch: str) -> bool:
    return bool(unicodedata.name(ch, ""))


def _foreign(cp: int) -> bool:
    return any(lo <= cp <= hi for lo, hi in _FOREIGN_RANGES)


def _indic_char(ch: str, cp: int, language: str) -> str:
    base = cp & ~0x7F
    target_base = _INDIC_BASE.get(language)
    if target_base is None or base == target_base or ch in "।॥":
        return ch  # English answers keep Indic words; the answer's own script is untouched
    rel = cp - base
    if 0x66 <= rel <= 0x6F:  # digits of any Indic script
        return chr(0x30 + rel - 0x66)
    if rel in _INDIC_DROP and language != "hi":
        return ""
    if language == "ta":
        return _TA_FROM_DEVA.get(chr(0x0900 + rel), "")
    target = chr(target_base + rel)
    return target if _is_assigned(target) else ""


def fix_script(text: str, language: str) -> str:
    """Rewrite stray letters from other Indic scripts into the answer's script; drop unrelated scripts."""
    if not text or text.isascii():
        return text
    out: list[str] = []
    for ch in text:
        cp = ord(ch)
        if 0x0900 <= cp <= 0x0DFF:
            out.append(_indic_char(ch, cp, language))
        elif cp >= 0x0370 and _foreign(cp):
            continue
        else:
            out.append(ch)
    return "".join(out)


def devanagari_to_script(text: str, language: str) -> str:
    """Kept for callers of the first version: same as fix_script."""
    return fix_script(text, language)
