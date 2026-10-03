import pytest
from backend.app.beneficiary import BeneficiaryContext, ContextChanged
from backend.app.rules import Decision, Fact, Truth
from backend.app.sessions import SessionStore, SessionError


def test_scope_only_collects_needed_facts_and_one_question():
    context = BeneficiaryContext()
    context.begin_scope('synthetic-rule', {'example_years','example_area'},0)
    assert context.ask_next(Decision(Truth.UNKNOWN,('example_years','example_area')),1) == 'example_years'
    with pytest.raises(ValueError):context.set_fact('identity_number',Fact(value='test'),1)
    context.set_fact('example_years',Fact(value=20,unit='years'),1)
    assert context.pending_field is None
    assert context.ask_next(Decision(Truth.TRUE),1) is None


def test_changing_person_clears_context_and_rejects_stale_writes():
    context = BeneficiaryContext()
    context.begin_scope('synthetic-rule', {'example_years'},0)
    context.set_fact('example_years',Fact(value=20,unit='years'),1)
    prior = context.id
    context.change_person()
    assert context.id != prior and context.facts == {} and context.pending_field is None
    assert context.scope_id is None and not context.allowed_fields
    with pytest.raises(ContextChanged):context.set_fact('example_years',Fact(value=99,unit='years'),1)


def test_owned_switch_does_not_change_other_session_or_reset_rate_limits():
    store = SessionStore()
    a, token_a = store.create('en')
    b, token_b = store.create('en')
    previous_b = b.beneficiary.id
    a.turns['test'] = 'cached response'
    store.rate_limit(a)
    with pytest.raises(SessionError):store.change_person(a.id,token_b,0)
    store.change_person(a.id,token_a,0)
    assert a.turns == {} and len(a.requests) == 1
    assert b.beneficiary.id == previous_b
