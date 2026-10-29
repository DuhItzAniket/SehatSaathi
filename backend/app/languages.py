import json
import re
from pathlib import Path
from typing import get_args
from backend.app.contracts import Language, LanguageCapability
from backend.app.locale_preview import validate_preview, Alias
from backend.app.hindi_preview import load_hindi

LOCALE_ROOT = Path(__file__).resolve().parents[2] / 'data' / 'locales'
# A file alone cannot enable a language. Registry and public contract must agree.
REGISTRY = json.loads((LOCALE_ROOT/'registry.json').read_text(encoding='utf-8'))
if set(REGISTRY['enabled']) != set(get_args(Language)) or len(REGISTRY['enabled']) != len(set(REGISTRY['enabled'])):
    raise ValueError('language_registry_contract_mismatch')
PACKS = {tag: json.loads((LOCALE_ROOT/f'{tag}.json').read_text(encoding='utf-8')) for tag in REGISTRY['enabled']}


def validate_pack(pack: dict, reference: dict) -> None:
    if not re.fullmatch(r'[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*', pack['id']):
        raise ValueError('invalid_locale_id')
    if not pack['label'].strip() or not re.fullmatch(r'[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*', pack['html_lang']):
        raise ValueError('invalid_locale_metadata')
    if pack['direction'] not in ('ltr', 'rtl') or pack['ui_review'] not in ('draft', 'reviewed'):
        raise ValueError('invalid_locale_metadata')
    for catalogue in ('ui', 'answers'):
        if pack[catalogue].keys() != reference[catalogue].keys():
            raise ValueError('incomplete_locale_catalogue')
        if any(not isinstance(v, str) or not v.strip() for v in pack[catalogue].values()):
            raise ValueError('empty_locale_text')
    asr, playback = pack['speech']['asr'], pack['speech']['playback']
    if type(asr['configured_for_preflight']) is not bool or (asr['language_hint'] is not None
            and not re.fullmatch(r'[a-z]{2}', asr['language_hint'])):
        raise ValueError('invalid_asr_hint')
    if asr['evaluation'] not in ('not_measured', 'measured') or playback['review'] not in ('missing', 'draft', 'reviewed'):
        raise ValueError('invalid_speech_review_state')
    if playback['mode'] not in ('disabled', 'local_preview'):
        raise ValueError('invalid_playback_mode')
    if playback['mode'] == 'local_preview':
        if not playback['language'] or playback['answers'].keys() != reference['answers'].keys():
            raise ValueError('incomplete_speech_catalogue')
        if any(not isinstance(v, str) or not v.strip() for v in playback['answers'].values()):
            raise ValueError('empty_speech_text')


if REGISTRY['default'] not in PACKS:
    raise ValueError('default_language_not_enabled')
for tag, pack in PACKS.items():
    if pack['id'] != tag:
        raise ValueError('language_pack_id_mismatch')
    validate_pack(pack, PACKS['en'])

# Admission is separate from historical AI reviews and never enables speech.
PREVIEW_ALIASES = {'kn': validate_preview(PACKS['kn'])} if 'kn' in PACKS else {}
if 'hi' in PACKS:
    hindi = load_hindi()
    if hindi is None:
        raise ValueError('hindi_preview_review_changed')
    PREVIEW_ALIASES['hi'] = [Alias.model_validate(alias) for alias in hindi[0]['aliases']]


def capabilities() -> list[LanguageCapability]:
    return [LanguageCapability(**{k: p[k] for k in ('id', 'label', 'html_lang', 'direction', 'ui_review')}) for p in PACKS.values()]


def answer_text(language: str, key: str) -> str:
    return PACKS[language]['answers'][key]


def speech_answer(language: str, key: str) -> tuple[str | None, str | None]:
    playback = PACKS[language]['speech']['playback']
    if playback['mode'] != 'local_preview' or not playback['language']:
        return None, None
    value = playback['answers'].get(key)
    return (value, playback['language']) if value else (None, None)


def asr_hint(language: str) -> str | None:
    asr = PACKS[language]['speech']['asr']
    if not asr['configured_for_preflight']:
        raise ValueError('language_asr_not_configured')
    return asr['language_hint']
