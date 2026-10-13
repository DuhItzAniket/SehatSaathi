"""Check inactive Kannada content and AI review bindings; never admit content."""
from copy import deepcopy
from datetime import date
import re
from typing import Literal

from pydantic import Field

from scripts.validate_health_cards import ROOT, Strict, read, require, validate_health_draft, validate_kannada_text
from scripts.validate_locale_drafts import digest
from scripts.validate_locale_review import text_digest
from scripts.validate_scheme_admission import validate as validate_scheme

PACKET = 'data/schemes/jsy-up-public-v1.json'
PARENT_REVIEW = 'data/schemes/jsy-up-public-review-v1.json'
CONSUMER = 'backend/app/scheme_screening.py'
DRAFT = 'data/locale-drafts/content/kn-jsy-up-public.json'
REVIEW = 'data/locale-reviews/kn-content.json'
NOTES = 'docs/evaluation/KANNADA_CONTENT_REVIEW.md'
HEALTH = 'docs/sources/drafts/health/health-kn-v2.json'
HEALTH_REVIEW = 'docs/sources/reviews/health/health-kn-115.json'
UNAVAILABLE_EN = 'This scheme check is unavailable. Ask the government health facility about JSY.'


class SchemeTranslation(Strict):
    schema_version: Literal[1]
    locale: Literal['kn']
    status: Literal['inactive']
    authorship: Literal['Codex (AI)']
    runtime_activation: Literal[False]
    packet_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    parent_review_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    canonical: dict
    english: dict[str, str]
    strings: dict[str, str]


class Decision(Strict):
    decision: Literal['meaning_preserved_with_limits']
    back_translation: str = Field(min_length=1)
    checked: str = Field(min_length=1)


class ContentReview(Strict):
    method: Literal['ai_content_translation_self_review']
    reviewer: Literal['Codex']
    locale: Literal['kn']
    reviewed_on: str
    native_speaker_approval: Literal[False]
    qualified_clinical_approval: Literal[False]
    official_scheme_approval: Literal[False]
    runtime_activation: Literal[False]
    speech_evaluated: Literal[False]
    scheme_draft_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    consumer_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    health_review_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    document_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    scheme_refresh_by: str
    health_recheck_due: str
    decisions: dict[str, Decision]
    unresolved: list[str] = Field(min_length=1)


def project_english(packet: dict) -> tuple[dict, dict[str, str]]:
    """Keep rules/evidence unchanged; extract every user-facing packet field."""
    canonical = deepcopy(packet)
    strings = {'title': canonical.pop('title'), 'unavailable': UNAVAILABLE_EN}
    strings.update({f'messages.{key}': value for key, value in canonical.pop('messages')['en'].items()})
    strings.update({f'limitations.{i}': value for i, value in enumerate(canonical.pop('limitations')['en'])})
    docs = canonical['documents']
    strings['documents.introduction'] = docs.pop('introductions')['en']
    strings.update({f'documents.limitations.{i}': value for i, value in enumerate(docs.pop('limitations')['en'])})
    for item in docs['items']:
        for choice in item['choices']:
            strings[f'documents.{item["id"]}.{choice["id"]}.label'] = choice.pop('labels')['en']
    application = canonical['application']
    strings.update({f'application.limitations.{i}': value for i, value in enumerate(application.pop('limitations')['en'])})
    for step in application['steps']:
        strings[f'application.{step["id"]}.title'] = step.pop('titles')['en']
        strings[f'application.{step["id"]}.text'] = step.pop('texts')['en']
    return canonical, strings


def validate(root=ROOT):
    # Validate the parent admission at its recorded review date, not today's date.
    # Offline history checks cannot renew an expired runtime admission.
    validate_scheme(root)
    parent = read(root/PACKET)
    parent_review = read(root/PARENT_REVIEW)
    draft = SchemeTranslation.model_validate(read(root/DRAFT))
    review = ContentReview.model_validate(read(root/REVIEW))
    require(draft.packet_digest == digest(parent), 'Scheme parent changed')
    require(draft.parent_review_digest == digest(parent_review), 'Scheme parent review changed')
    canonical, english = project_english(parent)
    require(digest(draft.canonical) == digest(canonical), 'Scheme rules or evidence changed')
    require(draft.english == english, 'English projection changed')
    require(set(draft.strings) == set(english), 'Incomplete scheme translation')
    for key, text in draft.strings.items():
        require(text.strip() and len(text) <= 2000, f'Invalid scheme text: {key}')
        validate_kannada_text(text)
        require(re.findall(r'\d+', text) == re.findall(r'\d+', english[key]), f'Numeric drift: {key}')
        for token in ('JSY', 'MCH', 'ASHA'):
            require(bool(re.search(rf'\b{token}\b', text)) == bool(re.search(rf'\b{token}\b', english[key])),
                    f'Protected name drift: {key}')
    require(review.scheme_draft_digest == digest(read(root/DRAFT)), 'Scheme translation changed after review')
    consumer = (root/CONSUMER).read_text(encoding='utf-8')
    require(UNAVAILABLE_EN in consumer and review.consumer_digest == text_digest(consumer), 'Scheme consumer changed')
    require(review.document_digest == text_digest((root/NOTES).read_text(encoding='utf-8')), 'Content review notes changed')
    require(set(review.decisions) == set(english), 'Incomplete scheme meaning review')
    require(all(d.back_translation.strip() and d.checked.strip() for d in review.decisions.values()), 'Empty meaning review')
    require(all(item.strip() for item in review.unresolved), 'Empty review limit')
    health = validate_health_draft(root/HEALTH, root)
    health_review = read(root/HEALTH_REVIEW)
    require(health.review.id == 'health-kn-115' and health.locale == 'kn', 'Wrong health translation')
    require(review.health_review_digest == digest(health_review), 'Health meaning review changed')
    require(health_review['native_speaker_approval'] is False, 'No native approval exists')
    require(review.health_recheck_due == health_review['recheck_due'], 'Health recheck deadline changed')
    english_review = read(root/'docs/sources/reviews/health/health-en-052.json')
    require(date.fromisoformat(review.health_recheck_due) <= date.fromisoformat(english_review['recheck_due']),
            'Translation cannot extend health review deadline')
    require(review.scheme_refresh_by == parent_review['refresh_by'], 'Translation cannot renew scheme admission')
    reviewed_on = date.fromisoformat(review.reviewed_on)
    require(max(date.fromisoformat(parent_review['approved_on']), date.fromisoformat(health_review['reviewed_on']))
            <= reviewed_on <= min(date.fromisoformat(review.scheme_refresh_by), date.fromisoformat(review.health_recheck_due)),
            'Content review date outside parent review window')
    return draft, review


if __name__ == '__main__':
    draft, _ = validate()
    print(f'Checked {len(draft.strings)} inactive Kannada scheme strings and three health cards. AI review is not clinical or native approval.')
