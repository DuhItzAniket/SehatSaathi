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


def _edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def is_wake_token_fuzzy(token: str) -> bool:
    """Exact pattern, or a Latin spelling within one edit of "sesha" (seshu, sesh, sessha ...)."""
    if is_wake_token(token):
        return True
    word = "".join(ch for ch in _norm(token) if "a" <= ch <= "z")
    return 4 <= len(word) <= 7 and min(_edit_distance(word, t) for t in ("sesha", "shesha", "seesha")) <= 1


MIN_WAKE_PROBABILITY = 0.35


def spot_primed_words(raw) -> float | None:
    """Decide from a Whisper pass primed with "Sesha" (prompt + hotword).

    `raw` are (text, start, end, probability) words. Priming can make Whisper echo its own
    prompt on unrelated speech ("Sesha. Hey Sesha. Hey ..."), which shows up as zero-length
    words, near-zero probabilities and the name repeated. Those passes are rejected; a real
    wake word is a normal-length word with reasonable probability.
    """
    head = raw[:4]
    if any((end - start) < 0.05 for _text, start, end, _p in head):
        return None  # zero-length words: the prompt echoed back
    if sum(1 for text, *_ in raw if is_wake_token_fuzzy(text)) >= 2:
        return None  # "Sesha ... Sesha": the prompt echoed back
    words = [(text, end) for text, _start, end, p in raw if p >= MIN_WAKE_PROBABILITY]
    return spot_in_words(words)


def spot_in_words(words) -> float | None:
    """End time (s) of the wake word if it is among the first words (after "hey"/"ok"), else None.

    `words` are (text, end_seconds) pairs from a timestamped ASR pass.
    """
    words = [(w.strip(), end) for w, end in words if w and w.strip()]
    for start in range(min(3, len(words))):
        if start and _norm(words[start - 1][0]) not in _PREFIXES:
            break
        candidates = [(words[start][0], words[start][1])]
        if start + 1 < len(words):
            candidates.append((words[start][0] + words[start + 1][0], words[start + 1][1]))
        for text, end in candidates:
            if is_wake_token_fuzzy(text):
                return float(end)
    return None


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
