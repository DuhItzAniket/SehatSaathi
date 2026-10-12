"""Synthetic critical-value/wording fixtures, not medical or scheme advice."""
from dataclasses import FrozenInstanceError, replace
from datetime import timedelta
import json
import pytest
from backend.app.critical_generation import CriticalTextContract, prepared_digest, validate_critical_draft
from backend.app.generation_validation import GenerationRejected
from backend.tests.test_generation_validation import context
from backend.tests.test_knowledge import TODAY, fixture_policy


EN = 'Synthetic Scheme A uses 30 tokens until 2026-10-31; this is not a real benefit.'
HI = 'Synthetic Scheme A mein 30 tokens hain, 2026-10-31 tak; yeh asli laabh nahin hai.'
QUALIFIER = 'Synthetic example only; do not use it for an application.'


def setup(language='en'):
    prepared, record = context(language)
    claims = [{'text': EN if language == 'en' else HI, 'source_ids': [record.id]},
              {'text': QUALIFIER, 'source_ids': [record.id]}]
    contract = CriticalTextContract(id='synthetic-contract', topic_id=prepared.topic_id,
        response_language=language, prepared_digest=prepared_digest(prepared),
        reviewed_on=TODAY, expires_on=TODAY + timedelta(days=5), claims=claims)
    raw = dict(topic_id=prepared.topic_id, response_language=language, claims=claims)
    args = dict(prepared=prepared, contract=contract, trusted_contracts={contract.id: contract.digest()},
                records=[record], admission=fixture_policy(), today=TODAY)
    return raw, args


def validate(raw, args):
    return validate_critical_draft(json.dumps(raw, ensure_ascii=False), **args)


@pytest.mark.parametrize('language', ['en', 'hi-en'])
def test_exact_reviewed_sequence_passes_with_no_display_or_speech_path(language):
    raw, args = setup(language)
    result = validate(raw, args)
    assert result.claims[0].text == (EN if language == 'en' else HI)
    assert result.contract_digest == args['contract'].digest()
    assert result.claims[0].sources[0].url == 'https://example.org/source'
    assert not hasattr(result, 'display_text') and not hasattr(result, 'speech_text')
    with pytest.raises(FrozenInstanceError):
        result.claims[0].text = 'changed'


@pytest.mark.parametrize(('before', 'after'), [
    ('30', '300'), ('30', '30.0'), ('30', 'thirty'), ('30', '३०'), ('30', '３０'),
    ('tokens', 'rupees'), ('tokens', 'mg'), ('2026-10-31', '2026-11-30'),
    ('2026-10-31', '31 October 2026'), ('Scheme A', 'Scheme B'),
    ('not a real', 'a real'), ('uses', 'guarantees'), ('30', '-30'),
    ('30', '3e1'), ('30', '0.03 thousand'), ('until', 'after'),
])
def test_changed_values_units_names_dates_and_qualifiers_fail(before, after):
    raw, args = setup()
    raw['claims'][0]['text'] = raw['claims'][0]['text'].replace(before, after)
    with pytest.raises(GenerationRejected, match='critical_claims_changed'):
        validate(raw, args)


@pytest.mark.parametrize('replacement', ['300 tokens', '30 rupees', '30 token', '30  tokens'])
def test_hinglish_cannot_change_critical_wording(replacement):
    raw, args = setup('hi-en')
    raw['claims'][0]['text'] = HI.replace('30 tokens', replacement)
    with pytest.raises(GenerationRejected, match='critical_claims_changed'):
        validate(raw, args)


@pytest.mark.parametrize('mutation', ['omit', 'reorder', 'duplicate', 'append', 'whitespace'])
def test_qualifiers_cannot_be_dropped_reordered_or_surrounded_by_new_prose(mutation):
    raw, args = setup()
    if mutation == 'omit': raw['claims'].pop()
    if mutation == 'reorder': raw['claims'].reverse()
    if mutation == 'duplicate': raw['claims'][1] = raw['claims'][0]
    if mutation == 'append': raw['claims'].append({'text': 'Invented instruction', 'source_ids': ['synthetic-card']})
    if mutation == 'whitespace': raw['claims'][0]['text'] += ' '
    with pytest.raises(GenerationRejected, match='critical_claims_changed'):
        validate(raw, args)


@pytest.mark.parametrize('mutation', ['missing', 'untrusted', 'digest', 'expired', 'future', 'changed_text', 'changed_source', 'context', 'language', 'topic', 'malformed'])
def test_contracts_must_be_current_trusted_and_bound_to_exact_context(mutation):
    raw, args = setup()
    contract = args['contract']
    if mutation == 'missing': args['contract'] = None
    if mutation == 'untrusted': args['trusted_contracts'] = {}
    if mutation == 'digest': args['trusted_contracts'] = {contract.id: '0' * 64}
    if mutation == 'expired': args['today'] += timedelta(days=6)
    if mutation == 'future': args['today'] -= timedelta(days=1)
    if mutation == 'changed_text': contract.claims[0].text = 'Changed'
    if mutation == 'changed_source': contract.claims[0].source_ids = ['another']
    if mutation == 'context': args['prepared'] = replace(args['prepared'], canonical_question='Changed public question')
    if mutation == 'language': args['prepared'] = replace(args['prepared'], language='hi-en')
    if mutation == 'topic': args['prepared'] = replace(args['prepared'], topic_id='other')
    if mutation == 'malformed': contract.claims = []
    with pytest.raises(GenerationRejected, match='critical_contract_unavailable'):
        validate(raw, args)


@pytest.mark.parametrize('mutation', ['withdrawn', 'body', 'scope', 'source_expired', 'conflict'])
def test_current_source_admission_is_required_even_with_trusted_contract(mutation):
    raw, args = setup()
    record = args['records'][0]
    if mutation == 'withdrawn': record.review = None
    if mutation == 'body': record.body = 'Changed'
    if mutation == 'scope': record.jurisdictions = ['other']
    if mutation == 'source_expired': record.effective_until = TODAY - timedelta(days=1)
    if mutation == 'conflict': record.conflicted = True
    with pytest.raises(GenerationRejected, match='prepared_evidence_unavailable'):
        validate(raw, args)


def test_claims_cannot_supply_contracts_or_bypass_reference_validation():
    raw, args = setup()
    raw['contract'] = args['contract'].model_dump(mode='json')
    with pytest.raises(GenerationRejected, match='draft_invalid'):
        validate(raw, args)
    del raw['contract']
    raw['claims'][0]['source_ids'] = ['invented']
    with pytest.raises(GenerationRejected, match='unknown_reference'):
        validate(raw, args)


def test_changed_citation_to_another_prepared_source_is_rejected():
    raw, args = setup()
    other = args['records'][0].model_copy(deep=True)
    other.id = 'second-card'
    other.review.content_digest = other.digest()
    args['records'].append(other)
    args['prepared'] = replace(args['prepared'],
        evidence=args['prepared'].evidence + ((other.id, other.body),),
        record_digests=args['prepared'].record_digests + ((other.id, other.digest()),))
    args['contract'].prepared_digest = prepared_digest(args['prepared'])
    args['trusted_contracts'] = {args['contract'].id: args['contract'].digest()}
    raw['claims'][0]['source_ids'] = [other.id]
    with pytest.raises(GenerationRejected, match='critical_claims_changed'):
        validate(raw, args)


def test_fixed_errors_do_not_echo_model_text():
    raw, args = setup()
    raw['claims'][0]['text'] = 'PRIVATE_SENTINEL'
    with pytest.raises(GenerationRejected) as error:
        validate(raw, args)
    assert str(error.value) == 'critical_claims_changed'


def test_exact_matching_is_not_proof_that_a_reviewer_was_correct():
    raw, args = setup()
    # Deliberately unsupported synthetic statement; tests the documented boundary.
    raw['claims'][0]['text'] = 'Synthetic claim without support in the fixture source.'
    args['contract'].claims[0].text = raw['claims'][0]['text']
    args['trusted_contracts'] = {args['contract'].id: args['contract'].digest()}
    assert validate(raw, args).claims
