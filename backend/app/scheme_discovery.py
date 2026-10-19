"""Discover current childbirth-check coverage from an explicitly selected place."""
from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator
from backend.app.contracts import StrictModel, Language, EvidenceItem
from backend.app.scheme_screening import load_localized_scheme

SchemeLocation = Literal['IN-UP', 'other']


class DiscoveryRequest(StrictModel):
    request_id: str
    session_id: str = Field(min_length=20, max_length=100)
    response_language: Language = 'en'
    location: SchemeLocation

    @field_validator('request_id')
    @classmethod
    def valid_uuid(cls, value: str) -> str:
        UUID(value)
        return value


class SchemeListing(StrictModel):
    scheme_id: Literal['jsy-up-public-v1']
    location: Literal['IN-UP']
    rule_version: str = Field(pattern=r'^[a-f0-9]{64}$')
    evidence_items: list[EvidenceItem] = Field(min_length=1, max_length=5)
    limitations: list[str] = Field(min_length=1, max_length=8)


class DiscoveryResponse(StrictModel):
    request_id: str
    response_language: Language
    location: SchemeLocation
    status: Literal['available', 'no_coverage', 'unavailable']
    items: list[SchemeListing] = Field(max_length=12)


def discover(request: DiscoveryRequest) -> DiscoveryResponse:
    # This catalogue's sole admitted branch is Uttar Pradesh delivery care.
    # An unlisted place says nothing about eligibility for the wider scheme.
    result = DiscoveryResponse(request_id=request.request_id, response_language=request.response_language,
        location=request.location, status='no_coverage', items=[])
    if request.location != 'IN-UP':
        return result
    packet, version = load_localized_scheme(request.response_language)
    if packet is None or version is None:
        return result.model_copy(update={'status': 'unavailable'})
    source_ids = {field.source_id for field in packet.fields.values()}
    listing = SchemeListing(scheme_id=packet.id, location='IN-UP', rule_version=version,
        evidence_items=[EvidenceItem(source_id=s.id, title=s.title, publisher=s.publisher, url=s.url,
            verified_at=s.retrieved_on, section=s.section, relationship='supports_answer')
            for s in packet.sources if s.id in source_ids],
        limitations=packet.limitations[request.response_language])
    return result.model_copy(update={'status': 'available', 'items': [listing]})
