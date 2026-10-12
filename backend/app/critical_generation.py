"""Exact reviewed wording for critical public topics; no provider or display route."""
from dataclasses import asdict, dataclass
from datetime import date
from hashlib import sha256
import json
from typing import Mapping

from pydantic import Field, ValidationError
from backend.app.contracts import Language, StrictModel
from backend.app.generation_validation import (
    DraftClaim, GenerationRejected, ReferenceCheckedClaim, SourceId,
    parse_draft, validate_references,
)
from backend.app.knowledge import AdmissionPolicy, KnowledgeRecord
from backend.app.provider_policy import PublicGenerationInput


def _digest(value: dict) -> str:
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                             separators=(',', ':')).encode('utf-8')).hexdigest()


def prepared_digest(prepared: PublicGenerationInput) -> str:
    """Bind the entire public context, including question, scope and evidence order."""
    return _digest(asdict(prepared))


class CriticalTextContract(StrictModel):
    id: SourceId
    topic_id: SourceId
    response_language: Language
    prepared_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    reviewed_on: date
    expires_on: date
    claims: list[DraftClaim] = Field(min_length=1, max_length=6)

    def digest(self) -> str:
        return _digest(self.model_dump(mode='json'))


@dataclass(frozen=True)
class CriticalCheckedDraft:
    """Internal result only. Review of statement meaning remains a separate task."""
    topic_id: str
    language: str
    contract_id: str
    contract_digest: str
    claims: tuple[ReferenceCheckedClaim, ...]


def validate_critical_draft(raw: str, prepared: PublicGenerationInput, *,
                            contract: CriticalTextContract | None,
                            trusted_contracts: Mapping[str, str],
                            records: list[KnowledgeRecord], admission: AdmissionPolicy,
                            today: date) -> CriticalCheckedDraft:
    """Accept the whole reviewed claim sequence, without paraphrasing or unit conversion.

    Contract and trusted digests must come from controlled server review artifacts,
    never provider output or request parameters. An empty registry denies all drafts.
    The same wrapper must handle every critical topic; a missing contract cannot
    fall back to reference-only validation.
    """
    try:
        if contract is None:
            raise ValueError('missing')
        # Revalidate rather than trusting mutable Pydantic objects passed by callers.
        approved = CriticalTextContract.model_validate(contract.model_dump())
        version = approved.digest()
        if (trusted_contracts.get(approved.id) != version
                or not approved.reviewed_on <= today <= approved.expires_on
                or approved.prepared_digest != prepared_digest(prepared)
                or approved.topic_id != prepared.topic_id
                or approved.response_language != prepared.language):
            raise ValueError('unavailable')
        expected = parse_draft(json.dumps({
            'topic_id': approved.topic_id,
            'response_language': approved.response_language,
            'claims': [claim.model_dump() for claim in approved.claims],
        }))
    except (ValueError, TypeError, KeyError, AttributeError, ValidationError):
        raise GenerationRejected('critical_contract_unavailable') from None

    # Recheck admission now: a previously reviewed contract cannot revive a source.
    checked = validate_references(raw, prepared, records=records, admission=admission, today=today)
    if len(checked.claims) != len(expected.claims):
        raise GenerationRejected('critical_claims_changed')
    for actual, required in zip(checked.claims, expected.claims, strict=True):
        if (actual.text != required.text
                or tuple(source.id for source in actual.sources) != tuple(required.source_ids)):
            raise GenerationRejected('critical_claims_changed')
    return CriticalCheckedDraft(checked.topic_id, checked.language, approved.id, version, checked.claims)
