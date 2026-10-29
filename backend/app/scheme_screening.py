"""Source-bound informational screening, never an award or rejection decision."""
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Literal
from uuid import UUID

from pydantic import Field, field_validator
from backend.app.contracts import StrictModel, Language, EvidenceItem
from backend.app.rules import Fact, Truth, evaluate, parse_rule
from backend.app.locale_preview import KN_UNAVAILABLE, translate_scheme
from backend.app.hindi_preview import HI_UNAVAILABLE, translate_hindi_scheme

ROOT = Path(__file__).resolve().parents[2]
PACKET_PATH = Path('data/schemes/jsy-up-public-v1.json')
REVIEW_PATH = Path('data/schemes/jsy-up-public-review-v1.json')
SCHEME_ID = 'jsy-up-public-v1'
FIELDS = ('delivery_state', 'pregnancy_delivery', 'delivery_facility')
ScreenStatus = Literal['potential_match', 'needs_information', 'outside_supported_scope', 'unavailable']


class ScreeningFacts(StrictModel):
    delivery_state: Literal['IN-UP', 'other'] | None = None
    pregnancy_delivery: bool | None = None
    delivery_facility: Literal['government_subcentre', 'government_phc', 'government_chc',
        'government_fru', 'government_district_general_ward', 'government_state_general_ward',
        'private', 'home', 'other'] | None = None


class ScreeningRequest(StrictModel):
    request_id: str
    session_id: str = Field(min_length=20, max_length=100)
    response_language: Language = 'en'
    facts: ScreeningFacts

    @field_validator('request_id')
    @classmethod
    def valid_uuid(cls, value: str) -> str:
        UUID(value)
        return value


class DocumentChoice(StrictModel):
    id: str = Field(min_length=1, max_length=80)
    label: str = Field(min_length=1, max_length=200)
    evidence: EvidenceItem


class DocumentItem(StrictModel):
    id: str = Field(min_length=1, max_length=80)
    choices: list[DocumentChoice] = Field(min_length=1, max_length=8)


class DocumentChecklist(StrictModel):
    scope: Literal['partial_source_notes']
    introduction: str = Field(min_length=1, max_length=1000)
    items: list[DocumentItem] = Field(min_length=1, max_length=12)
    limitations: list[str] = Field(min_length=1, max_length=8)


class ApplicationStep(StrictModel):
    id: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=200)
    text: str = Field(min_length=1, max_length=700)
    evidence: EvidenceItem


class ApplicationGuidance(StrictModel):
    scope: Literal['local_registration_help']
    channel: Literal['asha_in_person']
    steps: list[ApplicationStep] = Field(min_length=1, max_length=8)
    limitations: list[str] = Field(min_length=1, max_length=8)


class ScreeningResponse(StrictModel):
    request_id: str
    scheme_id: str
    rule_version: str | None
    status: ScreenStatus
    response_language: Language
    display_text: str
    missing_fields: list[str]
    evidence_items: list[EvidenceItem]
    limitations: list[str]
    document_checklist: DocumentChecklist | None = None
    application_guidance: ApplicationGuidance | None = None


class SchemeSource(StrictModel):
    id: str
    title: str
    publisher: str
    url: str = Field(pattern=r'^https://nhm\.gov\.in/')
    sha256: str = Field(pattern=r'^[a-f0-9]{64}$')
    retrieved_on: str
    section: str


class FieldEvidence(StrictModel):
    meaning: str
    source_id: str
    section: str


class DocumentChoiceSource(StrictModel):
    id: str = Field(min_length=1, max_length=80)
    labels: dict[Language, str]
    source_id: str
    section: str = Field(min_length=1, max_length=300)


class DocumentItemSource(StrictModel):
    id: str = Field(min_length=1, max_length=80)
    choices: list[DocumentChoiceSource] = Field(min_length=1, max_length=8)


class DocumentPacket(StrictModel):
    scope: Literal['partial_source_notes']
    introductions: dict[Language, str]
    items: list[DocumentItemSource] = Field(min_length=1, max_length=12)
    limitations: dict[Language, list[str]]


class ApplicationStepSource(StrictModel):
    id: str = Field(min_length=1, max_length=80)
    titles: dict[Language, str]
    texts: dict[Language, str]
    source_id: str
    section: str = Field(min_length=1, max_length=300)


class ApplicationPacket(StrictModel):
    scope: Literal['local_registration_help']
    channel: Literal['asha_in_person']
    steps: list[ApplicationStepSource] = Field(min_length=1, max_length=8)
    limitations: dict[Language, list[str]]


class SchemePacket(StrictModel):
    id: Literal['jsy-up-public-v1']
    purpose: Literal['published_criteria_screen']
    title: str
    rule: dict[str, Any]
    fields: dict[str, FieldEvidence]
    sources: list[SchemeSource] = Field(min_length=1, max_length=5)
    permission: Literal['permitted_with_attribution']
    permission_url: str = Field(pattern=r'^https://nhm\.gov\.in/')
    permission_snapshot_sha256: str = Field(pattern=r'^[a-f0-9]{64}$')
    effective_from: None
    effective_until: None
    messages: dict[str, dict[str, str]]
    limitations: dict[str, list[str]]
    documents: DocumentPacket
    application: ApplicationPacket


class SchemeReview(StrictModel):
    method: Literal['ai_scheme_review']
    reviewer: Literal['Codex']
    independent: Literal[False]
    official_approval: Literal[False]
    admitted_purpose: Literal['published_criteria_screen']
    approved_on: str
    refresh_by: str
    packet_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    field_decisions: dict[str, Literal['supported_in_scope']]
    languages_reviewed: list[Language]
    document_decisions: dict[str, Literal['supported_as_source_note']]
    application_decisions: dict[str, Literal['supported_as_navigation']]


def packet_digest(raw: dict) -> str:
    return sha256(json.dumps(raw, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def load_scheme(root: Path = ROOT, today: date | None = None) -> SchemePacket | None:
    """Reject altered, unreviewed or stale packages; do not fetch sources at runtime."""
    today = today or datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
    try:
        raw = json.loads((root/PACKET_PATH).read_text(encoding='utf-8'))
        packet = SchemePacket.model_validate(raw)
        review = SchemeReview.model_validate_json((root/REVIEW_PATH).read_bytes())
        approved, refresh = date.fromisoformat(review.approved_on), date.fromisoformat(review.refresh_by)
        if not approved <= today <= refresh or (refresh-approved).days > 30:
            return None
        if packet_digest(raw) != review.packet_digest:
            return None
        rule = parse_rule(packet.rule)
        source_ids = {source.id for source in packet.sources}
        if len(source_ids) != len(packet.sources) or any(date.fromisoformat(s.retrieved_on) > approved for s in packet.sources):
            return None
        if set(packet.fields) != set(FIELDS) or set(review.field_decisions) != set(FIELDS):
            return None
        if any(f.source_id not in source_ids or not f.section.strip() or not f.meaning.strip() for f in packet.fields.values()):
            return None
        pending, used = [rule], set()
        while pending:
            node = pending.pop()
            pending.extend(node.children)
            if node.field:
                used.add(node.field)
        if used != set(FIELDS):
            return None
        if set(review.languages_reviewed) != {'en', 'hi-en'} or set(packet.messages) != {'en', 'hi-en'} or set(packet.limitations) != {'en', 'hi-en'}:
            return None
        docs = packet.documents
        application = packet.application
        step_ids = [step.id for step in application.steps]
        if (len(set(step_ids)) != len(step_ids) or any(not i.strip() for i in step_ids)
            or set(step_ids) != set(review.application_decisions) or set(application.limitations) != {'en','hi-en'}):
            return None
        for step in application.steps:
            if step.source_id not in source_ids or not step.section.strip():
                return None
            for copies, limit in ((step.titles,200),(step.texts,700)):
                if set(copies) != {'en','hi-en'} or any(not t.strip() or len(t)>limit for t in copies.values()):
                    return None
        if set(docs.introductions) != {'en', 'hi-en'} or set(docs.limitations) != {'en', 'hi-en'}:
            return None
        item_ids = [item.id for item in docs.items]
        choices = [choice for item in docs.items for choice in item.choices]
        choice_ids = [choice.id for choice in choices]
        if any(not i.strip() for i in item_ids+choice_ids) or len(set(item_ids)) != len(item_ids) or len(set(choice_ids)) != len(choice_ids) or set(choice_ids) != set(review.document_decisions):
            return None
        for choice in choices:
            if choice.source_id not in source_ids or not choice.section.strip() or set(choice.labels) != {'en', 'hi-en'}:
                return None
            if any(not label.strip() or len(label) > 200 for label in choice.labels.values()):
                return None
        for language in ('en', 'hi-en'):
            if not 1 <= len(application.limitations[language]) <= 8 or any(not t.strip() or len(t)>2000 for t in application.limitations[language]):
                return None
            if not docs.introductions[language].strip() or len(docs.introductions[language]) > 1000:
                return None
            if not 1 <= len(docs.limitations[language]) <= 8 or any(not t.strip() or len(t)>2000 for t in docs.limitations[language]):
                return None
            messages = packet.messages[language]
            if set(messages) != {'potential_match', 'needs_information', 'outside_supported_scope'}:
                return None
            if any(not text.strip() or len(text) > 1800 for text in messages.values()):
                return None
            if not packet.limitations[language] or any(not text.strip() for text in packet.limitations[language]):
                return None
        return packet
    except (OSError, ValueError, KeyError, TypeError):
        return None


def load_localized_scheme(language: Language) -> tuple[SchemePacket | None, str | None]:
    """Discovery and screening use the same current packet and language admission."""
    packet = load_scheme()
    rule_version = packet_digest(packet.model_dump()) if packet else None
    if packet and language in ('kn', 'hi'):
        translated = (translate_scheme if language == 'kn' else translate_hindi_scheme)(packet.model_dump())
        try:
            packet = SchemePacket.model_validate(translated) if translated else None
        except ValueError:
            packet = None
    return packet, rule_version if packet else None


def screen(request: ScreeningRequest) -> ScreeningResponse:
    packet, rule_version = load_localized_scheme(request.response_language)
    if packet is None:
        text = (HI_UNAVAILABLE if request.response_language == 'hi' else KN_UNAVAILABLE if request.response_language == 'kn' else
                'This scheme check is unavailable. Ask the government health facility about JSY.'
                if request.response_language == 'en' else
                'Yeh yojana check abhi uplabdh nahi hai. Sarkari health centre se JSY ke baare mein poochhein.')
        return ScreeningResponse(request_id=request.request_id, scheme_id=SCHEME_ID, rule_version=None,
            status='unavailable', response_language=request.response_language, display_text=text,
            missing_fields=[], evidence_items=[], limitations=[])
    facts = {key: Fact(value=value) for key, value in request.facts.model_dump().items() if value is not None}
    decision = evaluate(parse_rule(packet.rule), facts)
    # FALSE is outside this published branch, never rejection from the whole scheme.
    status = {Truth.TRUE:'potential_match', Truth.UNKNOWN:'needs_information', Truth.FALSE:'outside_supported_scope'}[decision.truth]
    def evidence(source: SchemeSource, section: str | None = None) -> EvidenceItem:
        return EvidenceItem(source_id=source.id, title=source.title, publisher=source.publisher, url=source.url,
            verified_at=source.retrieved_on, section=section or source.section, relationship='supports_answer')
    checklist = None
    guidance = None
    if status == 'potential_match':
        sources = {source.id: source for source in packet.sources}
        docs = packet.documents
        checklist = DocumentChecklist(scope=docs.scope, introduction=docs.introductions[request.response_language],
            items=[DocumentItem(id=item.id, choices=[DocumentChoice(id=choice.id,
                label=choice.labels[request.response_language], evidence=evidence(sources[choice.source_id], choice.section))
                for choice in item.choices]) for item in docs.items], limitations=docs.limitations[request.response_language])
        application = packet.application
        guidance = ApplicationGuidance(scope=application.scope, channel=application.channel,
            steps=[ApplicationStep(id=step.id, title=step.titles[request.response_language],
                text=step.texts[request.response_language], evidence=evidence(sources[step.source_id],step.section))
                for step in application.steps], limitations=application.limitations[request.response_language])
    rule_source_ids = {field.source_id for field in packet.fields.values()}
    return ScreeningResponse(request_id=request.request_id, scheme_id=SCHEME_ID, rule_version=rule_version,
        status=status, response_language=request.response_language,
        display_text=packet.messages[request.response_language][status], missing_fields=list(decision.missing),
        evidence_items=[evidence(s) for s in packet.sources if s.id in rule_source_ids],
        limitations=packet.limitations[request.response_language], document_checklist=checklist, application_guidance=guidance)
