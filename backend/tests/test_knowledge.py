"""Synthetic admission fixtures; these are not clinical approvals."""
from datetime import date, timedelta
import pytest
from backend.app.knowledge import AdmissionPolicy, KnowledgeRecord, Review
TODAY = date(2026, 10, 4)


def fixture_record():
    record = KnowledgeRecord(id='synthetic-card', kind='health', title='Synthetic example', body='Test content only', source_url='https://example.org/source', publisher='Synthetic publisher', source_version='test-v1', source_sha256='a'*64, section='Test', jurisdictions=['IN'], languages=['en'], retrieved_on=TODAY, effective_from=TODAY, effective_until=TODAY+timedelta(days=30), permission='permitted', permission_evidence_id='test-permission', synthetic=True)
    record.review = Review(reviewer_id='synthetic-reviewer', role='clinical', content_digest=record.digest(), evidence_id='test-approval', approved_on=TODAY, expires_on=TODAY+timedelta(days=10))
    return record


def fixture_policy():
    return AdmissionPolicy(reviewers={'synthetic-reviewer':'clinical'}, evidence_ids=['test-permission','test-approval'], allow_synthetic=True)


def test_default_policy_admits_nothing():
    assert AdmissionPolicy().admit([fixture_record()], TODAY) == []


def test_changed_text_invalidates_approval():
    record = fixture_record()
    assert fixture_policy().admit([record], TODAY) == [record]
    record.body = 'Modified test content'
    assert 'review_invalid' in fixture_policy().rejection_reasons(record, TODAY)


@pytest.mark.parametrize('change,reason', [({'permission':'restricted'},'permission_missing'), ({'effective_until':TODAY-timedelta(days=1)},'outside_validity'), ({'conflicted':True},'source_conflict'), ({'review':None},'review_missing')])
def test_exclusions(change, reason):
    record = fixture_record().model_copy(update=change)
    assert reason in fixture_policy().rejection_reasons(record, TODAY)


def test_duplicate_ids_and_expired_reviews():
    record = fixture_record()
    with pytest.raises(ValueError):
        fixture_policy().admit([record,record], TODAY)
    assert fixture_policy().admit([record], TODAY+timedelta(days=11)) == []
