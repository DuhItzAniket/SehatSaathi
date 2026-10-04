from typing import get_args
import pytest
from pydantic import ValidationError
from backend.app.intent_data import Intent, IntentSample, audit_samples


def sample(**changes):
    values = dict(id='synthetic-example', language='en', text='Hello', outcome='in_scope', intent='greeting',
                  origin='synthetic_fixture', author_id='synthetic-author', speaker_group='synthetic-speaker',
                  scenario_group='synthetic-scenario', paraphrase_group='synthetic-family', consent_evidence_id=None,
                  reviewer_id=None, review_evidence_id=None)
    return IntentSample(**(values | changes))


def test_collection_has_twelve_labels_and_separate_negative_outcomes():
    assert len(get_args(Intent)) == 12
    assert sample(outcome='out_of_scope', intent=None).intent is None
    with pytest.raises(ValidationError):
        sample(outcome='needs_clarification', intent='greeting')
    with pytest.raises(ValidationError):
        sample(intent='conversational_followup')


def test_consent_and_independent_review_cannot_be_omitted_or_self_signed():
    with pytest.raises(ValidationError):
        sample(origin='human_authored')
    with pytest.raises(ValidationError):
        sample(reviewer_id='synthetic-author', review_evidence_id='synthetic-review')
    result = audit_samples([sample(origin='human_authored', consent_evidence_id='unverified-reference')])
    assert result['problems'] == ['unverified_consent']


def test_synthetic_and_machine_drafts_cannot_be_reported_as_held_out_human_data():
    synthetic = audit_samples([sample(split='test')])
    assert 'synthetic_fixture_in_dataset_split' in synthetic['problems']
    machine = audit_samples([sample(origin='machine_drafted', split='test')])
    assert 'nonhuman_evaluation_example' in machine['problems'] and not machine['structural_checks_passed']
    assert not audit_samples([])['structural_checks_passed']


def test_related_examples_cannot_leak_across_splits_even_with_distinct_ids():
    train = sample(id='first', origin='human_authored', consent_evidence_id='synthetic-consent',
                   reviewer_id='synthetic-reviewer', review_evidence_id='synthetic-review', split='train')
    test = train.model_copy(update={'id':'second', 'author_id':'another-author', 'speaker_group':'another-speaker',
                                    'scenario_group':'another-scenario', 'split':'test'})
    result = audit_samples([train, test], trusted_consent=['synthetic-consent'],
                           trusted_reviews=['synthetic-review'], reviewers=['synthetic-reviewer'])
    assert result['problems'] == ['related_examples_cross_splits'] and not result['structural_checks_passed']
    distinct = test.model_copy(update={'paraphrase_group':'another-family', 'text':'  HELLO  '})
    assert 'related_examples_cross_splits' in audit_samples([train, distinct])['problems']


def test_duplicate_and_partially_assigned_collection_is_not_split_ready():
    assert 'duplicate_sample_id' in audit_samples([sample(), sample()])['problems']
    assert 'mixed_assigned_and_unassigned_rows' in audit_samples([sample(), sample(id='other', split='train')])['problems']
