"""Offline validation stages for future public generation; no provider or UI route."""
from dataclasses import dataclass
from datetime import date
import json
import re
import unicodedata
from typing import Annotated

from pydantic import Field, ValidationError
from backend.app.contracts import Language, StrictModel
from backend.app.knowledge import AdmissionPolicy, KnowledgeRecord
from backend.app.provider_policy import PublicGenerationInput

SourceId = Annotated[str, Field(pattern=r'^[a-z0-9][a-z0-9-]{0,79}$')]
MAX_DRAFT_BYTES = 16_384
# No model-provided links/markup. Source links are rebuilt from admitted metadata.
LINK_OR_MARKUP = re.compile(r'(?i)(?:[a-z][a-z0-9+.-]*\s*:\s*[/\\]{2}|(?:https?|mailto|tel|data|javascript):|www\.|[^\W_]+\.[^\W\d_]|[<>]|\[[^\]]*\]\s*[\[(])')


class GenerationRejected(ValueError):
    """Only a fixed reason code is exposed; never include provider output."""


class DraftClaim(StrictModel):
    text: str = Field(min_length=1, max_length=500)
    source_ids: list[SourceId] = Field(min_length=1, max_length=5)


class GenerationDraft(StrictModel):
    topic_id: SourceId
    response_language: Language
    claims: list[DraftClaim] = Field(min_length=1, max_length=6)


@dataclass(frozen=True)
class ResolvedSource:
    id: str
    title: str
    publisher: str
    url: str
    section: str
    retrieved_on: date
    record_digest: str


@dataclass(frozen=True)
class ReferenceCheckedClaim:
    text: str
    sources: tuple[ResolvedSource, ...]


@dataclass(frozen=True)
class ReferenceCheckedDraft:
    """Reference identity only. This is not an AnswerEnvelope or permission to display."""
    topic_id: str
    language: str
    claims: tuple[ReferenceCheckedClaim, ...]


def _unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('duplicate_key')
        value[key] = item
    return value


def parse_draft(raw: str) -> GenerationDraft:
    try:
        if not isinstance(raw,str) or len(raw.encode('utf-8')) > MAX_DRAFT_BYTES:
            raise ValueError('size')
        draft = GenerationDraft.model_validate(json.loads(raw,object_pairs_hook=_unique_object))
    except (ValueError, TypeError, UnicodeError, RecursionError, ValidationError):
        raise GenerationRejected('draft_invalid') from None
    if sum(len(c.text) for c in draft.claims)>1800:
        raise GenerationRejected('draft_too_long')
    for claim in draft.claims:
        normalized=unicodedata.normalize('NFKC',claim.text)
        if not normalized.strip() or LINK_OR_MARKUP.search(normalized) or any(unicodedata.category(c).startswith('C') for c in normalized):
            raise GenerationRejected('claim_text_invalid')
        if len(set(claim.source_ids))!=len(claim.source_ids):
            raise GenerationRejected('duplicate_reference')
    return draft


def validate_references(raw: str, prepared: PublicGenerationInput, *, records: list[KnowledgeRecord],
                        admission: AdmissionPolicy, today: date) -> ReferenceCheckedDraft:
    draft=parse_draft(raw)
    if draft.topic_id!=prepared.topic_id or draft.response_language!=prepared.language:
        raise GenerationRejected('draft_context_mismatch')
    try:
        allowed=dict(prepared.evidence)
        digests=dict(prepared.record_digests)
        if not allowed or len(allowed)!=len(prepared.evidence) or len(digests)!=len(prepared.record_digests) or set(allowed)!=set(digests):
            raise ValueError('context')
        current={r.id:r for r in admission.admit(records,today)
                 if prepared.language in r.languages and prepared.jurisdiction in r.jurisdictions and r.kind!='urgent'}
        if any(id not in current or current[id].body!=body or current[id].digest()!=digests[id] for id,body in allowed.items()):
            raise ValueError('evidence')
    except (ValueError,TypeError,KeyError):
        raise GenerationRejected('prepared_evidence_unavailable') from None
    checked=[]
    for claim in draft.claims:
        if any(id not in allowed for id in claim.source_ids):
            raise GenerationRejected('unknown_reference')
        sources=[]
        for id in claim.source_ids:
            r=current[id]
            sources.append(ResolvedSource(r.id,r.title,r.publisher,r.source_url,r.section,r.retrieved_on,r.digest()))
        checked.append(ReferenceCheckedClaim(claim.text,tuple(sources)))
    return ReferenceCheckedDraft(draft.topic_id,draft.response_language,tuple(checked))
