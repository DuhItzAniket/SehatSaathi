"""Explicit admission of additional text previews, separate from draft reviews."""
from copy import deepcopy
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from typing import Literal

from pydantic import Field
from backend.app.contracts import StrictModel

ROOT = Path(__file__).resolve().parents[2]
ADMISSION = 'data/locales/admissions/kn.json'
PACK = 'data/locales/kn.json'
ALIASES = 'data/locales/resources/kn.json'
SCHEME = 'data/schemes/translations/kn.json'
BOUND_PATHS = {
    PACK, ALIASES, SCHEME, 'data/locale-drafts/kn.json', 'data/locale-reviews/kn.json',
    'data/locale-drafts/resources/kn.json', 'data/locale-drafts/content/kn-jsy-up-public.json',
    'data/locale-reviews/kn-content.json',
}
KN_UNAVAILABLE = 'ಈ ಯೋಜನೆಯ ಪರಿಶೀಲನೆ ಈಗ ಲಭ್ಯವಿಲ್ಲ. JSY ಬಗ್ಗೆ ಸರ್ಕಾರಿ ಆರೋಗ್ಯ ಕೇಂದ್ರದಲ್ಲಿ ಕೇಳಿ.'


class Admission(StrictModel):
    locale: Literal['kn']
    stage: Literal['development_text_preview']
    reviewed_by: Literal['Codex (AI)']
    activated_on: str
    native_speaker_approval: Literal[False]
    clinical_approval: Literal[False]
    speech_enabled: Literal[False]
    health_content_enabled: Literal[False]
    bindings: dict[str, str]


class Alias(StrictModel):
    text: str = Field(min_length=1)
    answer_key: Literal['greeting', 'help', 'schemes', 'health']
    meaning: str = Field(min_length=1)


def read(root, path):
    return json.loads((root/path).read_text(encoding='utf-8'))


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def validate_preview(pack: dict, root=ROOT) -> list[Alias]:
    """A draft or a new registry entry alone cannot activate this preview."""
    record = Admission.model_validate(read(root, ADMISSION))
    date.fromisoformat(record.activated_on)
    if set(record.bindings) != BOUND_PATHS:
        raise ValueError('preview_binding_inventory_changed')
    for path, expected in record.bindings.items():
        if digest(read(root, path)) != expected:
            raise ValueError('preview_review_binding_changed')
    if digest(pack) != record.bindings[PACK] or pack != read(root, 'data/locale-drafts/kn.json'):
        raise ValueError('preview_pack_differs_from_review')
    if pack['speech']['asr']['configured_for_preflight'] or pack['speech']['playback']['mode'] != 'disabled':
        raise ValueError('preview_speech_not_admitted')
    aliases = read(root, ALIASES)
    if aliases != read(root, 'data/locale-drafts/resources/kn.json')['aliases']:
        raise ValueError('preview_aliases_differ_from_review')
    original = read(root, 'data/locale-drafts/content/kn-jsy-up-public.json')
    original.update(status='development_text_preview', runtime_activation=True)
    if read(root, SCHEME) != original or original['strings']['unavailable'] != KN_UNAVAILABLE:
        raise ValueError('preview_scheme_differs_from_review')
    return [Alias.model_validate(alias) for alias in aliases]


def translate_scheme(packet: dict, root=ROOT) -> dict | None:
    """Overlay reviewed copy only while the exact parent remains admitted."""
    try:
        validate_preview(read(root, PACK), root)
        draft = read(root, SCHEME)
        if (draft['packet_digest'] != digest(packet)
                or draft['parent_review_digest'] != digest(read(root, 'data/schemes/jsy-up-public-review-v1.json'))):
            return None
        result = deepcopy(packet)
        strings = draft['strings']
        result['messages']['kn'] = {key: strings[f'messages.{key}'] for key in packet['messages']['en']}
        result['limitations']['kn'] = [strings[f'limitations.{i}'] for i in range(len(packet['limitations']['en']))]
        docs = result['documents']
        docs['introductions']['kn'] = strings['documents.introduction']
        docs['limitations']['kn'] = [strings[f'documents.limitations.{i}'] for i in range(len(docs['limitations']['en']))]
        for item in docs['items']:
            for choice in item['choices']:
                choice['labels']['kn'] = strings[f'documents.{item["id"]}.{choice["id"]}.label']
        application = result['application']
        application['limitations']['kn'] = [strings[f'application.limitations.{i}'] for i in range(len(application['limitations']['en']))]
        for step in application['steps']:
            step['titles']['kn'] = strings[f'application.{step["id"]}.title']
            step['texts']['kn'] = strings[f'application.{step["id"]}.text']
        return result
    except (OSError, ValueError, KeyError, TypeError):
        return None
