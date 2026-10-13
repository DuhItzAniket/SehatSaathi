"""Validate offline health drafts and their source scope, never clinical truth."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Literal
import unicodedata

from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[1]


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)


class Reference(Strict):
    source_id: str = Field(min_length=1)
    section_id: str = Field(min_length=1)
    pdf_page: int = Field(ge=1)


class Claim(Strict):
    id: str = Field(pattern=r'^[a-z][a-z0-9-]+$')
    text: str = Field(min_length=1, max_length=500)
    evidence: list[Reference] = Field(min_length=1, max_length=5)
    qualifier_notes: list[str] = Field(min_length=1)


class Card(Strict):
    id: str = Field(pattern=r'^[a-z][a-z0-9-]+$')
    title: str = Field(min_length=1, max_length=100)
    audience: str = Field(min_length=1)
    claims: list[Claim] = Field(min_length=1, max_length=5)
    use_limits: list[str] = Field(min_length=1)


class Capabilities(Strict):
    health_answers: Literal[False]
    urgent_routing: Literal[False]
    treatment_advice: Literal[False]


class ReviewPointer(Strict):
    id: str = Field(pattern=r'^[a-z][a-z0-9-]+$')
    method: Literal['ai_source_review', 'ai_translation_review']
    reviewed_on: str


class TranslationSource(Strict):
    draft: str
    sha256: str = Field(pattern=r'^[a-f0-9]{64}$')


class HealthDraft(Strict):
    schema_version: Literal[1, 2]
    id: str = Field(pattern=r'^[a-z][a-z0-9-]+$')
    kind: Literal['health_card_drafts']
    locale: Literal['en', 'hi-en', 'kn']
    authored_by: Literal['Codex (AI)']
    authored_on: str
    status: Literal['draft', 'ai_reviewed']
    review: ReviewPointer | None
    admitted: Literal[False]
    enabled_capabilities: Capabilities
    source_versions: dict[str, str] = Field(min_length=1)
    inspection_id: str
    inspection_sha256: str = Field(pattern=r'^[a-f0-9]{64}$')
    attribution: str = Field(min_length=1)
    translation_of: TranslationSource | None = None
    cards: list[Card] = Field(min_length=1, max_length=20)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def validate_review(draft: HealthDraft, path: Path, root: Path):
    pointer = draft.review
    require(pointer is not None, 'Missing AI review')
    review = read(root/'docs/sources/reviews/health'/f'{pointer.id}.json')
    require(review['id'] == pointer.id and review['method'] == pointer.method, 'Review identity mismatch')
    require(pointer.method == ('ai_source_review' if draft.locale == 'en' else 'ai_translation_review'), 'Review method does not match language')
    require(review['reviewed_on'] == pointer.reviewed_on, 'Review date mismatch')
    require(date.fromisoformat(review['reviewed_on']) >= date.fromisoformat(draft.authored_on), 'Review predates draft')
    require(review['reviewer'] == {'name': 'Codex', 'type': 'ai', 'independent': False,
                                 'qualified_clinician': False, 'human_reviewer': None}, 'Review must disclose AI authorship')
    require(review['admission_authorized'] is False and review['clinical_approval'] is False, 'Review cannot activate content')
    require(review['reviewed_draft'] == path.relative_to(root).as_posix(), 'Reviewed path mismatch')
    require(review['reviewed_draft_sha256'] == sha256(path.read_bytes()).hexdigest(), 'Reviewed draft changed')
    original = (root/review['original_draft']).resolve()
    require(original.is_relative_to((root/'docs/sources/drafts/health').resolve()) and original != path.resolve(), 'Invalid original draft path')
    require(review['original_draft_sha256'] == sha256(original.read_bytes()).hexdigest(), 'Original draft changed')
    require(review['source_versions'] == draft.source_versions and review['inspection_sha256'] == draft.inspection_sha256, 'Review source mismatch')
    require(review['locale'] == draft.locale, 'Review language mismatch')
    if draft.locale != 'en':
        require(draft.translation_of is not None and review['english_draft_sha256'] == draft.translation_of.sha256, 'Translation review English version mismatch')
    require(set(review['card_decisions']) == {c.id for c in draft.cards}, 'Incomplete card review')
    require(set(review['claim_decisions']) == {c.id for card in draft.cards for c in card.claims}, 'Incomplete claim review')
    for decision in [*review['card_decisions'].values(), *review['claim_decisions'].values()]:
        require(decision['decision'] == 'source_supported_with_limits' and decision['reason'].strip(), 'Missing review finding')
    require(review['unresolved'] and all(x.strip() for x in review['unresolved']), 'Missing review limits')


def validate_kannada_text(text: str):
    """Script sanity only; this cannot establish meaning or native fluency."""
    require(any(ch.isalpha() and 'KANNADA' in unicodedata.name(ch, '') for ch in text),
            'Kannada display text must contain Kannada letters')
    require(all(not ch.isalpha() or any(script in unicodedata.name(ch, '')
                                       for script in ('KANNADA', 'LATIN')) for ch in text),
            'Kannada display text contains an unexpected script')


def validate_translation(draft: HealthDraft, root: Path):
    if draft.locale == 'en':
        require(draft.translation_of is None, 'English source cannot be a translation')
        return
    pointer = draft.translation_of
    require(pointer is not None, 'Missing English translation source')
    source = (root/pointer.draft).resolve()
    require(source.is_relative_to((root/'docs/sources/drafts/health').resolve()), 'Invalid translation path')
    require(sha256(source.read_bytes()).hexdigest() == pointer.sha256, 'English source changed')
    original = read(source)
    require(original['locale'] == 'en' and original['status'] == 'ai_reviewed', 'Translation needs reviewed English')
    english = validate_health_draft(source, root.resolve())
    require(english.source_versions == draft.source_versions and english.inspection_sha256 == draft.inspection_sha256, 'Translation evidence changed')
    originals = {card.id: card for card in english.cards}
    require(set(originals) == {card.id for card in draft.cards}, 'Translation card coverage changed')
    for card in draft.cards:
        claims = {claim.id: claim for claim in originals[card.id].claims}
        require(set(claims) == {claim.id for claim in card.claims}, 'Translation claim coverage changed')
        for text in [card.title, *[claim.text for claim in card.claims]]:
            if draft.locale == 'hi-en':
                require(all(not ch.isalpha() or 'LATIN' in unicodedata.name(ch, '') for ch in text), 'Hinglish display text must use Roman letters')
            else:
                validate_kannada_text(text)
        for claim in card.claims:
            require(claim.evidence == claims[claim.id].evidence, 'Translation source mapping changed')
            require(re.findall(r'\d+(?:\.\d+)?', claim.text) == re.findall(r'\d+(?:\.\d+)?', claims[claim.id].text), 'Translation numeric values changed')
            require(re.findall(r'\b(?:ASHA|ANM)\b', claim.text) == re.findall(r'\b(?:ASHA|ANM)\b', claims[claim.id].text), 'Translation health worker names changed')


def validate_health_draft(path: Path, root: Path = ROOT) -> HealthDraft:
    root = root.resolve()
    path = path.resolve()
    draft = HealthDraft.model_validate(read(path))
    date.fromisoformat(draft.authored_on)
    if draft.schema_version == 1:
        require(draft.status == 'draft' and draft.review is None, 'Draft cannot imply review')
    else:
        require(draft.status == 'ai_reviewed' and draft.review is not None, 'Missing AI review status')
    require(draft.attribution.strip(), 'Missing attribution')
    artifacts = {a['id']: a for a in read(root/'docs/sources/acquired.json')['artifacts']}
    permissions = [a for p in read(root/'docs/sources/permissions.json')['policies'] for a in p['selected_artifacts']]
    inspection_path = root/'docs/sources/health-extraction-review.json'
    inspection = read(inspection_path)
    require(sha256(inspection_path.read_bytes()).hexdigest() == draft.inspection_sha256, 'Inspection changed')
    require(inspection['id'] == draft.inspection_id, 'Inspection identity mismatch')
    require(inspection['admitted'] is False and inspection['runtime_enabled'] is False, 'Inspection cannot activate content')
    sections = {s['id']: s for s in inspection['allowed_sections']}
    for source_id, digest in draft.source_versions.items():
        require(source_id in artifacts and artifacts[source_id]['sha256'] == digest, 'Source version mismatch')
        matches = [p for p in permissions if p['id'] == source_id]
        require(len(matches) == 1 and matches[0]['sha256'] == digest
                and matches[0]['text_reuse_decision'] == 'permitted_with_attribution', 'Source permission missing')
        require(inspection['artifact_id'] == source_id and inspection['source_sha256'] == digest, 'Source inspection mismatch')
    card_ids = [c.id for c in draft.cards]
    claim_ids = [c.id for card in draft.cards for c in card.claims]
    require(len(card_ids) == len(set(card_ids)) and len(claim_ids) == len(set(claim_ids)), 'Duplicate card or claim ID')
    for card in draft.cards:
        require(card.title.strip() and card.audience.strip() and all(x.strip() for x in card.use_limits), 'Empty card context')
        for claim in card.claims:
            require(claim.text.strip() and all(x.strip() for x in claim.qualifier_notes), 'Empty claim or qualifier')
            for ref in claim.evidence:
                require(ref.source_id in draft.source_versions, 'Unbound source reference')
                require(ref.section_id in sections, 'Section outside inspected scope')
                require(ref.pdf_page == sections[ref.section_id]['pdf_page'], 'Section page mismatch')
                require(ref.pdf_page <= artifacts[ref.source_id]['pages'], 'Source page outside document')
    if draft.schema_version == 2:
        validate_review(draft, path, root)
    validate_translation(draft, root)
    return draft


def main():
    paths = sorted((ROOT/'docs/sources/drafts/health').glob('*.json'))
    for path in paths:
        validate_health_draft(path)
    print(f'Checked {len(paths)} inactive health draft packet(s). Structural source checks do not establish medical accuracy.')


if __name__ == '__main__':
    main()
