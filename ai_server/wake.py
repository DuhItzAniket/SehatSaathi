"""Wake word "SeSha" (short for SehatSaathi), spotted in ASR transcripts.

Hands-free mode sends each detected speech burst to /api/voice with wake=true. Here we
decide whether the transcript starts with the wake word, optionally after "hey"/"ok",
and return the question that follows it.

ASR engines spell a made-up name inconsistently (Sesha, Shesha, सेशा, शेषा, ಸೇಶಾ,
சேஷா, శేషా ...), so we match a sound pattern rather than fixed spellings:
  sibilant + e/ee/ai vowel + sibilant + optional long a,
written per script. The vowel pattern rules out similar words such as शिशु (shishu,
infant) or "sasta" (an extra consonant).
"""

from __future__ import annotations

import re
import unicodedata

_LATIN = re.compile(r"^(?:s|sh)(?:e|ee|ae|ay|ai|ei|i|a)(?:s|sh|ss|z)(?:a|aa|ah)?$")

# (sibilants, e-vowel signs, long-a sign) for each Indic script used by the app
_INDIC = {
    "deva": ("सशष", "ेीै", "ा"),  # े ी ै / ा
    "knda": ("ಸಶಷ", "ೆೇೈ", "ಾ"),  # ೆ ೇ ೈ / ಾ
    "taml": ("சஷஸ", "ெேை", "ா"),  # ெ ே ை / ா
    "telu": ("సశష", "ెేై", "ా"),  # ె ే ై / ా
}
# The first vowel may also be the inherent "a" (no sign): IndicConformer writes सेशा as शषा.
_INDIC_RE = [
    re.compile(f"^[{s}][{e}]?[{s}]{a}?$") for s, e, a in _INDIC.values()
]

_PREFIXES = {"hey", "hi", "ok", "okay", "o", "he", "हे", "ओके", "ए", "अरे", "ಹೇ", "ஹே", "ஏய்", "హే", "ఓకే"}
_EDGE_PUNCT = ".,!?;:'\"“”‘’()[]-–—।॥"


def _norm(token: str) -> str:
    token = unicodedata.normalize("NFC", token).casefold().strip(_EDGE_PUNCT)
    return token.replace("‌", "").replace("‍", "")


def is_wake_token(token: str) -> bool:
    token = _norm(token)
    if not token:
        return False
    return bool(_LATIN.match(token)) or any(rx.match(token) for rx in _INDIC_RE)


def split_wake(text: str) -> tuple[bool, str]:
    """(found, remainder). The wake word must be within the first three words."""
    tokens = (text or "").split()
    for start in range(min(3, len(tokens))):
        # allow "hey"/"ok" before it, and the name split in two ("se sha", "से शा")
        if start and _norm(tokens[start - 1]) not in _PREFIXES:
            break
        candidates = [(tokens[start], start + 1)]
        if start + 1 < len(tokens):
            candidates.append((tokens[start] + tokens[start + 1], start + 2))
        for joined, end in candidates:
            if is_wake_token(joined):
                rest = " ".join(tokens[end:]).strip().lstrip(_EDGE_PUNCT).strip()
                return True, rest
    return False, ""


WAKE_PROMPT = {
    "en": "Yes, I'm listening. Please tell me.",
    "hi": "हाँ जी, बोलिए। मैं सुन रही हूँ।",
    "kn": "ಹೇಳಿ, ನಾನು ಕೇಳುತ್ತಿದ್ದೇನೆ.",
    "ta": "சொல்லுங்கள், நான் கேட்கிறேன்.",
    "te": "చెప్పండి, నేను వింటున్నాను.",
}
