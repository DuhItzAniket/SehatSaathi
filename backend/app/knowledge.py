"""Admission boundary for curated content; production has no approvals by default."""
from datetime import date
from hashlib import sha256
import json
from typing import Literal
from urllib.parse import urlsplit
from pydantic import Field, field_validator
from backend.app.contracts import StrictModel


class Review(StrictModel):
    reviewer_id: str = Field(min_length=1)
    role: Literal['clinical', 'scheme']
    content_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    evidence_id: str = Field(min_length=1)
    approved_on: date
    expires_on: date


class KnowledgeRecord(StrictModel):
    id: str = Field(pattern=r'^[a-z0-9][a-z0-9-]{0,79}$')
    kind: Literal['health', 'scheme', 'urgent']
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=10000)
    source_url: str
    publisher: str = Field(min_length=1)
    source_version: str = Field(min_length=1)
    source_sha256: str = Field(pattern=r'^[a-f0-9]{64}$')
    section: str = Field(min_length=1)
    jurisdictions: list[str] = Field(min_length=1, max_length=20)
    languages: list[str] = Field(min_length=1, max_length=20)
    retrieved_on: date
    effective_from: date
    effective_until: date
    permission: Literal['permitted', 'unknown', 'restricted'] = 'unknown'
    permission_evidence_id: str | None = None
    review: Review | None = None
    conflicted: bool = False
    synthetic: bool = False

    @field_validator('source_url')
    @classmethod
    def official_link_shape(cls, value):
        parsed = urlsplit(value)
        if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError('invalid_source_url')
        return value

    def digest(self) -> str:
        payload = self.model_dump(mode='json', exclude={'review'})
        return sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


class AdmissionPolicy:
    """Roster and evidence IDs come from controlled review records, never API input.

    This validates supplied approval metadata; it cannot certify a human's expertise
    or a source licence. Those require the documented independent review process.
    """
    def __init__(self, *, reviewers=None, evidence_ids=(), allow_synthetic=False):
        self.reviewers = dict(reviewers or {})
        self.evidence_ids = frozenset(evidence_ids)
        self.allow_synthetic = allow_synthetic

    def rejection_reasons(self, record: KnowledgeRecord, today: date) -> tuple[str, ...]:
        reasons = []
        if record.synthetic and not self.allow_synthetic:
            reasons.append('synthetic_record')
        if record.permission != 'permitted' or record.permission_evidence_id not in self.evidence_ids:
            reasons.append('permission_missing')
        if not record.effective_from <= today <= record.effective_until or record.retrieved_on > today:
            reasons.append('outside_validity')
        if record.conflicted:
            reasons.append('source_conflict')
        review = record.review
        required_role = 'scheme' if record.kind == 'scheme' else 'clinical'
        if not review:
            reasons.append('review_missing')
        elif (review.content_digest != record.digest() or review.role != required_role
              or self.reviewers.get(review.reviewer_id) != required_role
              or review.evidence_id not in self.evidence_ids
              or not record.retrieved_on <= review.approved_on <= today <= review.expires_on):
            reasons.append('review_invalid')
        return tuple(reasons)

    def admit(self, records: list[KnowledgeRecord], today: date) -> list[KnowledgeRecord]:
        ids = [record.id for record in records]
        if len(ids) != len(set(ids)):
            raise ValueError('duplicate_record_ids')
        return [record for record in records if not self.rejection_reasons(record, today)]
