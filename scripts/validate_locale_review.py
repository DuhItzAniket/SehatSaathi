"""Verify inactive AI review bindings and synthetic mappings, never language fluency."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Literal
import unicodedata

from pydantic import Field

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.contracts import StrictModel
from backend.app.languages import PACKS
from backend.app.scheme_screening import ScreeningFacts
from scripts.validate_locale_drafts import digest, validate_draft

PreviewKey = Literal['greeting', 'help', 'schemes', 'health']
CANONICAL_CHOICES = {
    'schemeUP': ('delivery_state', 'IN-UP'),
    'schemeElsewhere': ('delivery_state', 'other'),
    'schemeYes': ('pregnancy_delivery', True),
    'schemeNo': ('pregnancy_delivery', False),
    'schemeSubcentre': ('delivery_facility', 'government_subcentre'),
    'schemePHC': ('delivery_facility', 'government_phc'),
    'schemeCHC': ('delivery_facility', 'government_chc'),
    'schemeFRU': ('delivery_facility', 'government_fru'),
    'schemeDistrict': ('delivery_facility', 'government_district_general_ward'),
    'schemeStateHospital': ('delivery_facility', 'government_state_general_ward'),
    'schemePrivate': ('delivery_facility', 'private'),
    'schemeHome': ('delivery_facility', 'home'),
    'schemeOther': ('delivery_facility', 'other'),
}


class Alias(StrictModel):
    text: str = Field(min_length=1, max_length=200)
    answer_key: PreviewKey
    meaning: str = Field(min_length=1)


class Choice(StrictModel):
    ui_key: str
    field: Literal['delivery_state', 'pregnancy_delivery', 'delivery_facility']
    value: str | bool


class Uncertainty(StrictModel):
    ui_key: Literal['schemeUnsure']
    action: Literal['pause_without_fact']


class SyntheticCase(StrictModel):
    text: str
    expected: PreviewKey | None
    reason: str = Field(min_length=1)


class Resources(StrictModel):
    id: Literal['kn']
    status: Literal['inactive']
    authorship: Literal['ai_authored']
    matching: Literal['whole_message_nfc_casefold_whitespace_edge_punctuation']
    aliases: list[Alias] = Field(min_length=1)
    scheme_choices: list[Choice]
    uncertainty: Uncertainty
    synthetic_cases: list[SyntheticCase] = Field(min_length=1)


class Review(StrictModel):
    id: Literal['kn']
    method: Literal['ai_language_self_review']
    reviewer: Literal['Codex']
    recorded_on: str
    native_speaker_approval: Literal[False]
    clinical_approval: Literal[False]
    runtime_activation: Literal[False]
    speech_evaluated: Literal[False]
    baseline_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    draft_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    resources_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    document_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    scheme_component_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    reviewed_keys: dict[str, list[str]]
    missing_evidence: list[str] = Field(min_length=1)


def text_digest(text: str) -> str:
    """Bind actual text but ignore Git's platform-specific line endings."""
    return sha256(text.replace('\r\n', '\n').encode('utf-8')).hexdigest()


def normalize_alias(value: str) -> str:
    # Preserve words, quotes, negation, digits and script. No fuzzy/prefix match.
    return ' '.join(unicodedata.normalize('NFC', value).casefold().split()).strip(' .!?')


def resolve_alias(value: str, resources: Resources) -> PreviewKey | None:
    """Offline review helper only. No production caller or scheme-fact output."""
    normalized = normalize_alias(value)
    return next((alias.answer_key for alias in resources.aliases
                 if normalize_alias(alias.text) == normalized), None)


def validate_review(baseline: dict, draft: dict, resources_raw: dict, review_raw: dict,
                    document: str, scheme_component: str) -> Resources:
    review = Review.model_validate(review_raw)
    date.fromisoformat(review.recorded_on)
    resources = Resources.model_validate(resources_raw)
    if draft['id'] != review.id or review.id in PACKS or draft['ui_review'] != 'draft':
        raise ValueError('review_must_remain_inactive')
    bindings = {
        'baseline_digest': digest(baseline), 'draft_digest': digest(draft),
        'resources_digest': digest(resources_raw), 'document_digest': text_digest(document),
        'scheme_component_digest': text_digest(scheme_component),
    }
    if any(getattr(review, key) != value for key, value in bindings.items()):
        raise ValueError('locale_review_binding_changed')
    if review.reviewed_keys != {key: sorted(draft[key]) for key in ('ui', 'answers')}:
        raise ValueError('locale_review_coverage_incomplete')
    normalized = [normalize_alias(alias.text) for alias in resources.aliases]
    if any(not value for value in normalized) or len(set(normalized)) != len(normalized):
        raise ValueError('empty_or_duplicate_alias')
    for key, answer in {'exampleHelp': 'help', 'exampleSchemes': 'schemes', 'exampleHealth': 'health'}.items():
        if resolve_alias(draft['ui'][key], resources) != answer:
            raise ValueError('sample_question_mapping_changed')
    choices = {choice.ui_key: (choice.field, choice.value) for choice in resources.scheme_choices}
    if len(choices) != len(resources.scheme_choices) or choices != CANONICAL_CHOICES:
        raise ValueError('canonical_scheme_mapping_changed')
    for choice in resources.scheme_choices:
        if choice.ui_key not in draft['ui']:
            raise ValueError('missing_scheme_label')
        ScreeningFacts.model_validate({choice.field: choice.value})
    for case in resources.synthetic_cases:
        if resolve_alias(case.text, resources) != case.expected:
            raise ValueError('synthetic_alias_case_failed')
    return resources


def main() -> None:
    read = lambda path: json.loads((ROOT / path).read_text(encoding='utf-8'))
    baseline = read('data/locales/en.json')
    draft = read('data/locale-drafts/kn.json')
    manifest = next(record for record in read('data/locale-drafts/manifest.json') if record['id'] == 'kn')
    validate_draft(draft, baseline, manifest)
    resources = validate_review(baseline, draft, read('data/locale-drafts/resources/kn.json'),
        read('data/locale-reviews/kn.json'),
        (ROOT / 'docs/evaluation/KANNADA_LANGUAGE_REVIEW.md').read_text(encoding='utf-8'),
        (ROOT / 'frontend/src/components/SchemeCheck.tsx').read_text(encoding='utf-8'))
    print(f'Kannada AI review bindings, {len(resources.aliases)} inactive aliases, '
          f'{len(resources.scheme_choices)} button mappings and {len(resources.synthetic_cases)} synthetic cases passed. '
          'No native-speaker, clinical, runtime or speech approval is established.')


if __name__ == '__main__':
    main()
