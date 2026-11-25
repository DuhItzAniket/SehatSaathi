"""Which language did the person actually use?

The app sends the language the user selected, but people often ask in another one (for
example English selected, question spoken in Hindi). The reply should follow the language
of the question, in text and in voice.

- Typed text: the dominant native script decides (Devanagari -> hi, Kannada script -> kn,
  Tamil -> ta, Telugu -> te). Latin text is Hindi when it carries romanized-Hindi (Hinglish)
  function words, otherwise English. Romanized Kannada/Tamil/Telugu is not detected.
- Speech: Whisper's language-identification probabilities, restricted to the five supported
  languages, override the selection only when they are confident (stricter between the
  Dravidian languages, which Whisper confuses more often).
"""

from __future__ import annotations

import re
import unicodedata

LANGS = ("en", "hi", "kn", "ta", "te")

_SCRIPT_RANGES = {
    "hi": ((0x0900, 0x097F), (0xA8E0, 0xA8FF)),
    "kn": ((0x0C80, 0x0CFF),),
    "te": ((0x0C00, 0x0C7F),),
    "ta": ((0x0B80, 0x0BFF),),
}

# Romanized Hindi words that are rare in English sentences (no "sir", "pet", "din", "ho", and not
# "the" or "main": they made "What is the dose ..." or "the main symptoms ..." look like Hindi).
HINGLISH_MARKERS = frozenset("""
mujhe mujh mera meri mere hamara hamari humko hume humein tumhe aapko aap apna apni apne
hai hain hoon hun tha thi raha rahi rahe hoga hogi kya kyu kyun kyon kaise kaisa kaisi kab kahan kaha
kaun kitna kitni kitne nahi nahin nhi mat aur bhi ko ka ki ke se mein mai par wala wali
karo kare karu karna karein karen kijiye chahiye sakta sakti sakte batao bataiye bataye bolo
bukhar bukhaar dard khansi khasi zukam jukam ulti dast dawai dawa davai ilaj ilaaj aspatal haspatal
bachcha bachche baccha bacche bachi beta beti pati patni mummy papa sardi garmi pani paani khana
yojana yojna sarkari kaha kahin abhi jaldi thoda bahut accha acha theek thik haan haa ji dhanyavad
""".split())

_WORD = re.compile(r"[a-z']+")


def script_counts(text: str) -> dict[str, int]:
    counts = {code: 0 for code in (*_SCRIPT_RANGES, "latin", "other")}
    for ch in unicodedata.normalize("NFC", text or ""):
        cat = unicodedata.category(ch)
        if not (cat.startswith("L") or cat.startswith("M")):
            continue
        cp = ord(ch)
        for code, ranges in _SCRIPT_RANGES.items():
            if any(lo <= cp <= hi for lo, hi in ranges):
                counts[code] += 1
                break
        else:
            counts["latin" if cp < 0x0250 else "other"] += 1
    return counts


def hinglish_markers(text: str) -> int:
    return sum(1 for word in _WORD.findall((text or "").casefold()) if word in HINGLISH_MARKERS)


def detect_text_language(text: str, preferred: str) -> tuple[str, str]:
    """Return (language, reason) for a typed or transcribed question."""
    counts = script_counts(text)
    letters = sum(counts.values())
    if letters == 0:
        return preferred, "no_letters"
    native = max(_SCRIPT_RANGES, key=lambda code: counts[code])
    if counts[native] / letters >= 0.5:
        return native, "script"
    if counts["latin"] / letters >= 0.5:
        words = _WORD.findall(text.casefold())
        markers = hinglish_markers(text)
        if markers >= 2 or (markers >= 1 and len(words) <= 3):
            return "hi", "hinglish_words"
        if preferred == "hi" and markers == 1:
            return "hi", "hinglish_words"
        return "en", "latin_script"
    return preferred, "mixed_script"


DRAVIDIAN = frozenset({"kn", "ta", "te"})


def choose_spoken_language(preferred: str, probs: dict[str, float] | None, duration_s: float = 99.0) -> tuple[str, str]:
    """Pick the language to transcribe and answer in from restricted LID probabilities."""
    if not probs or duration_s < 1.0:
        return preferred, "selected"
    top = max(probs, key=probs.get)
    if top == preferred:
        return preferred, "detected_same"
    p_top, p_pref = probs.get(top, 0.0), probs.get(preferred, 0.0)
    threshold = 0.85 if {top, preferred} <= DRAVIDIAN else 0.70
    if p_top >= threshold and p_top - p_pref >= 0.40:
        return top, "detected_other"
    return preferred, "selected_uncertain"
