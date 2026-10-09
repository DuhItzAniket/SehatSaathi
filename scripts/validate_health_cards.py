"""Validate offline health drafts and their source scope, never clinical truth."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from typing import Literal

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


class HealthDraft(Strict):
    schema_version: Literal[1]
    id: str = Field(pattern=r'^[a-z][a-z0-9-]+$')
    kind: Literal['health_card_drafts']
    locale: Literal['en', 'hi-en']
    authored_by: Literal['Codex (AI)']
    authored_on: str
    status: Literal['draft']
    review: None
    admitted: Literal[False]
    enabled_capabilities: Capabilities
    source_versions: dict[str, str] = Field(min_length=1)
    inspection_id: str
    inspection_sha256: str = Field(pattern=r'^[a-f0-9]{64}$')
    attribution: str = Field(min_length=1)
    cards: list[Card] = Field(min_length=1, max_length=20)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def validate_health_draft(path: Path, root: Path = ROOT) -> HealthDraft:
    draft = HealthDraft.model_validate(read(path))
    date.fromisoformat(draft.authored_on)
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
    return draft


def main():
    paths = sorted((ROOT/'docs/sources/drafts/health').glob('*.json'))
    for path in paths:
        validate_health_draft(path)
    print(f'Checked {len(paths)} inactive health draft packet(s). Structural source checks do not establish medical accuracy.')


if __name__ == '__main__':
    main()
