"""Synthetic boolean signals only; no clinical validity is claimed."""
import json
from unittest.mock import Mock
from backend.app.rules import Fact
from backend.app.safety import SafetyEngine, dispatch_safety
from backend.app.knowledge import AdmissionPolicy
from backend.tests.test_knowledge import fixture_policy, fixture_record, TODAY


def policy(priority, signal, suffix):
    record = fixture_record()
    record.id = 'synthetic-'+suffix
    record.kind = 'urgent'
    record.body = json.dumps({'expression':{'op':'eq','field':signal,'value':True},'priority':priority,'response':'Synthetic response '+suffix})
    record.review.content_digest = record.digest()
    return record


def test_disabled_real_policy_is_never_enabled_by_synthetic_records():
    engine = SafetyEngine([policy(100,'example_flag','high')],AdmissionPolicy())
    assert engine.assess({'example_flag':Fact(value=True)},jurisdiction='IN',language='en',today=TODAY).status == 'unavailable'


def test_priority_preempts_ordinary_handler():
    engine = SafetyEngine([policy(1,'example_flag','low'),policy(100,'example_flag','high')],fixture_policy())
    result = engine.assess({'example_flag':Fact(value=True)},jurisdiction='IN',language='en',today=TODAY)
    ordinary = Mock()
    assert dispatch_safety(result,ordinary).record_id == 'synthetic-high'
    ordinary.assert_not_called()


def test_unknown_negated_wrong_scope_and_changed_policy():
    record = policy(100,'example_flag','high')
    engine = SafetyEngine([record],fixture_policy())
    assert engine.assess({},jurisdiction='IN',language='en',today=TODAY).status == 'unresolved'
    assert engine.assess({'example_flag':Fact(value=False)},jurisdiction='IN',language='en',today=TODAY).status == 'no_match'
    assert engine.assess({},jurisdiction='ELSEWHERE',language='en',today=TODAY).status == 'unavailable'
    record.body = '{}'
    assert engine.assess({},jurisdiction='IN',language='en',today=TODAY).status == 'unavailable'
