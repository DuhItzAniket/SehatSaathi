"""Public contracts. Unknown fields and implicit coercions are rejected."""
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Language = Literal['en', 'hi-en', 'kn', 'hi']
AnswerKind = Literal['answer', 'clarification', 'urgent', 'insufficient_evidence', 'out_of_scope', 'error']


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, json_schema_serialization_defaults_required=True)


class SessionRequest(StrictModel):
    response_language: Language = 'en'


class SessionResponse(StrictModel):
    session_id: str
    ownership_token: str
    expires_in_seconds: int


class TurnRequest(StrictModel):
    request_id: str
    turn_id: str
    session_id: str = Field(min_length=20, max_length=100)
    text: str = Field(min_length=1, max_length=2000)
    input_mode: Literal['text', 'voice'] = 'text'
    response_language: Language = 'en'
    transcript_confirmed: bool = True
    auto_send_consented: bool = False

    @field_validator('request_id', 'turn_id')
    @classmethod
    def valid_uuid(cls, value: str) -> str:
        UUID(value)
        return value

    @field_validator('text')
    @classmethod
    def nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError('blank_text')
        return value

    @model_validator(mode='after')
    def confirmed_voice(self):
        if self.input_mode == 'voice' and not (self.transcript_confirmed or self.auto_send_consented):
            raise ValueError('transcript_confirmation_required')
        return self


class EvidenceItem(StrictModel):
    source_id: str
    title: str
    publisher: str
    url: str
    verified_at: str
    section: str
    relationship: Literal['supports_answer', 'official_navigation']


class AnswerEnvelope(StrictModel):
    request_id: str
    turn_id: str
    session_id: str
    answer_id: str
    kb_version: str
    kind: AnswerKind
    response_language: Language
    display_text: str = Field(min_length=1, max_length=1800)
    speech_text: str | None = None
    speech_language: str | None = None
    evidence_items: list[EvidenceItem] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)


class LanguageCapability(StrictModel):
    id: Language
    label: str
    html_lang: str
    direction: Literal['ltr', 'rtl'] = 'ltr'
    ui_review: Literal['draft', 'reviewed'] = 'draft'


class Capabilities(StrictModel):
    profile: str
    languages: list[LanguageCapability]
    text_enabled: bool
    recording_practice_enabled: bool
    transcription_enabled: bool
    transcription_provider: str | None
    transcription_mode: Literal['local', 'cloud'] | None = None
    transcription_languages: list[Language] = Field(default_factory=list)
    cloud_disclosure: str | None
    disclosure_version: str | None = None
    transcription_disclosures: dict[str, str] = Field(default_factory=dict)
    generation_enabled: bool
    clinical_rules_enabled: bool
    coverage: list[str]
    kb_version: str
    max_audio_seconds: int
    max_audio_bytes: int
    max_text_characters: int


class ErrorEnvelope(StrictModel):
    error_code: str
    message_key: str
    request_id: str
    retryable: bool


class TranscriptEnvelope(StrictModel):
    request_id: str
    session_id: str
    text: str
    language: str | None = None
    confidence: float | None = None
    requires_confirmation: bool = True
