import json
from pathlib import Path
from backend.app.contracts import LanguageCapability

LOCALE_ROOT = Path(__file__).resolve().parents[2] / 'data' / 'locales'
# The registry is deliberately explicit: placing a draft file does not enable a language.
PACKS = {tag: json.loads((LOCALE_ROOT/f'{tag}.json').read_text(encoding='utf-8')) for tag in ('en', 'hi-en')}


def capabilities() -> list[LanguageCapability]:
    return [LanguageCapability(**{k: p[k] for k in ('id', 'label', 'html_lang', 'direction', 'ui_review')}) for p in PACKS.values()]


def answer_text(language: str, key: str) -> str:
    return PACKS[language]['answers'][key]
