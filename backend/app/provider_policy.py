"""Explicit provider modes. Personal chat text has no generation route."""
from dataclasses import dataclass
from datetime import date
from typing import Literal
from pydantic import Field
from backend.app.contracts import StrictModel, Language
from backend.app.knowledge import AdmissionPolicy, KnowledgeRecord
from typing import get_args


class ProviderDenied(ValueError):
    pass


class ProviderApproval(StrictModel):
    provider: Literal['groq', 'gemini']
    purpose: Literal['transcription', 'public_generation']
    account_reference: str = Field(min_length=1, max_length=100)
    evidence_id: str = Field(min_length=1, max_length=100)
    reviewed_on: date
    expires_on: date
    personal_audio_allowed: bool = False
    disclosure_version: str = Field(min_length=1, max_length=100)


@dataclass(frozen=True)
class PublicTopic:
    id: str
    canonical_question: str
    evidence_ids: tuple[str, ...]
    jurisdiction: str


@dataclass(frozen=True)
class PublicGenerationInput:
    topic_id: str
    language: str
    canonical_question: str
    evidence: tuple[tuple[str, str], ...]
    jurisdiction: str
    record_digests: tuple[tuple[str, str], ...]


class ProviderPolicy:
    def __init__(self, *, approvals=(), trusted_evidence=(), transcription_enabled=False, generation_enabled=False):
        self.approvals = tuple(approvals)
        self.trusted_evidence = frozenset(trusted_evidence)
        self.transcription_enabled = transcription_enabled
        self.generation_enabled = generation_enabled

    def approval(self, provider: str, purpose: str, today: date) -> ProviderApproval:
        enabled = self.transcription_enabled if purpose == 'transcription' else self.generation_enabled
        if enabled:
            for approval in self.approvals:
                if (approval.provider == provider and approval.purpose == purpose
                    and approval.evidence_id in self.trusted_evidence
                    and approval.reviewed_on <= today <= approval.expires_on):
                    return approval
        raise ProviderDenied('provider_not_approved')

    def authorize_audio(self, *, consent: bool, disclosure_version: str, today: date):
        approval = self.approval('groq', 'transcription', today)
        if not consent or not approval.personal_audio_allowed or disclosure_version != approval.disclosure_version:
            raise ProviderDenied('audio_consent_required')
        return approval

    def prepare_public(self, topic_id: str, *, language: Language, topics: dict[str, PublicTopic], records: list[KnowledgeRecord], admission: AdmissionPolicy, today: date) -> PublicGenerationInput:
        self.approval('gemini', 'public_generation', today)
        topic = topics.get(topic_id)
        if not topic or topic.id != topic_id or not topic.evidence_ids or len(set(topic.evidence_ids)) != len(topic.evidence_ids) or language not in get_args(Language):
            raise ProviderDenied('public_topic_unavailable')
        eligible = {r.id:r for r in admission.admit(records,today)
                    if language in r.languages and topic.jurisdiction in r.jurisdictions and r.kind != 'urgent'}
        if any(id not in eligible for id in topic.evidence_ids):
            raise ProviderDenied('public_evidence_unavailable')
        # Only a maintainer-curated canonical topic and admitted excerpts cross this boundary.
        # No argument exists for raw questions, sessions, transcripts or beneficiary facts.
        return PublicGenerationInput(topic.id,language,topic.canonical_question,tuple((id,eligible[id].body) for id in topic.evidence_ids),
            topic.jurisdiction,tuple((id,eligible[id].digest()) for id in topic.evidence_ids))
