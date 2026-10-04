"""Offline intent collection contracts. No dataset is loaded by the live app."""
from collections import defaultdict
import unicodedata
from typing import Literal
from pydantic import Field, field_validator, model_validator
from backend.app.contracts import Language, StrictModel

Intent = Literal['health_information', 'symptom_information', 'maternal_child_information',
                 'immunisation_information', 'scheme_discovery', 'scheme_eligibility',
                 'scheme_benefits', 'scheme_documents', 'scheme_application_steps',
                 'conversational_followup', 'repeat_or_language_change', 'greeting']


class IntentSample(StrictModel):
    id: str = Field(pattern=r'^[a-z0-9][a-z0-9-]{0,79}$')
    language: Language
    text: str = Field(min_length=1, max_length=2000)
    outcome: Literal['in_scope', 'out_of_scope', 'needs_clarification']
    intent: Intent | None
    context: str | None = Field(default=None, max_length=2000)
    origin: Literal['human_authored', 'machine_drafted', 'synthetic_fixture']
    author_id: str = Field(pattern=r'^[a-z0-9][a-z0-9-]{0,79}$')
    speaker_group: str = Field(pattern=r'^[a-z0-9][a-z0-9-]{0,79}$')
    scenario_group: str = Field(pattern=r'^[a-z0-9][a-z0-9-]{0,79}$')
    paraphrase_group: str = Field(pattern=r'^[a-z0-9][a-z0-9-]{0,79}$')
    consent_evidence_id: str | None = Field(pattern=r'^[a-z0-9][a-z0-9-]{0,79}$')
    reviewer_id: str | None = Field(pattern=r'^[a-z0-9][a-z0-9-]{0,79}$')
    review_evidence_id: str | None = Field(pattern=r'^[a-z0-9][a-z0-9-]{0,79}$')
    split: Literal['unassigned', 'train', 'development', 'test'] = 'unassigned'

    @field_validator('text')
    @classmethod
    def meaningful_text(cls, value):
        if not value.strip():
            raise ValueError('blank_utterance')
        return value

    @model_validator(mode='after')
    def consistent_annotations(self):
        if (self.outcome == 'in_scope') != (self.intent is not None):
            raise ValueError('intent_outcome_mismatch')
        if self.origin == 'human_authored' and not self.consent_evidence_id:
            raise ValueError('consent_evidence_required')
        if bool(self.reviewer_id) != bool(self.review_evidence_id):
            raise ValueError('incomplete_review_metadata')
        if self.reviewer_id == self.author_id:
            raise ValueError('independent_label_review_required')
        if self.intent == 'conversational_followup' and not self.context:
            raise ValueError('followup_context_required')
        return self


def audit_samples(samples: list[IntentSample], *, trusted_consent=(), trusted_reviews=(), reviewers=()) -> dict:
    """Check supplied metadata. A maintainer must verify the real evidence behind IDs."""
    problems = []
    ids = set()
    groups = defaultdict(set)
    counts = defaultdict(int)
    frozen = any(sample.split != 'unassigned' for sample in samples)
    for sample in samples:
        if sample.id in ids:
            problems.append('duplicate_sample_id')
        ids.add(sample.id)
        counts[(sample.language, sample.outcome, sample.intent)] += 1
        if sample.origin == 'human_authored' and sample.consent_evidence_id not in trusted_consent:
            problems.append('unverified_consent')
        if sample.split != 'unassigned':
            if sample.origin == 'synthetic_fixture':
                problems.append('synthetic_fixture_in_dataset_split')
            if sample.split in ('development', 'test') and sample.origin != 'human_authored':
                problems.append('nonhuman_evaluation_example')
            if sample.reviewer_id not in reviewers or sample.review_evidence_id not in trusted_reviews:
                problems.append('unverified_label_review')
            for key in ('author_id', 'speaker_group', 'scenario_group', 'paraphrase_group'):
                groups[(key, getattr(sample, key))].add(sample.split)
            normalized = ' '.join(unicodedata.normalize('NFC', sample.text).casefold().split())
            context = ' '.join(unicodedata.normalize('NFC', sample.context or '').casefold().split())
            groups[('normalized_input', normalized+'\0'+context)].add(sample.split)
        elif frozen:
            problems.append('mixed_assigned_and_unassigned_rows')
    if any(len(splits) > 1 for splits in groups.values()):
        problems.append('related_examples_cross_splits')
    return {'samples': len(samples), 'problems': sorted(set(problems)),
            'structural_checks_passed': bool(samples) and not problems,
            'origins': {origin: sum(s.origin == origin for s in samples)
                        for origin in ('human_authored', 'machine_drafted', 'synthetic_fixture')},
            'counts': [{'language': language, 'outcome': outcome, 'intent': intent, 'count': count}
                       for (language, outcome, intent), count in sorted(counts.items())]}
