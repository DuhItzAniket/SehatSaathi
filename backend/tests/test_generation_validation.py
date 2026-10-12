"""Synthetic output-boundary tests; no provider, medical evidence or user dataset."""
from dataclasses import FrozenInstanceError, replace
from datetime import timedelta
import json
import pytest
from backend.app.generation_validation import GenerationRejected, validate_references
from backend.app.provider_policy import ProviderPolicy, PublicTopic
from backend.tests.test_provider_policy import approval
from backend.tests.test_knowledge import TODAY,fixture_record,fixture_policy


def context(language='en'):
    record=fixture_record()
    record.languages=[language];record.review.content_digest=record.digest()
    provider=ProviderPolicy(approvals=[approval('public_generation')],trusted_evidence=['synthetic-preflight'],generation_enabled=True)
    topic=PublicTopic('synthetic-topic','Synthetic public question',(record.id,),'IN')
    prepared=provider.prepare_public(topic.id,language=language,topics={topic.id:topic},records=[record],admission=fixture_policy(),today=TODAY)
    return prepared,record


def draft(text='Synthetic statement',ids=None):
    return dict(topic_id='synthetic-topic',response_language='en',claims=[dict(text=text,source_ids=['synthetic-card'] if ids is None else ids)])


def check(raw,prepared=None,record=None,today=TODAY):
    if prepared is None:prepared,record=context()
    return validate_references(raw if isinstance(raw,str) else json.dumps(raw),prepared,records=[record],admission=fixture_policy(),today=today)


def test_references_are_resolved_from_admitted_metadata_and_result_is_immutable():
    result=check(draft())
    assert result.claims[0].sources[0].url=='https://example.org/source'
    assert result.claims[0].sources[0].publisher=='Synthetic publisher'
    with pytest.raises(FrozenInstanceError):result.claims[0].text='changed'
    assert not hasattr(result,'display_text')


@pytest.mark.parametrize('ids',[[],['invented'],['synthetic-card','invented'],['synthetic-card','synthetic-card'],['https://example.org/source']])
def test_unknown_empty_duplicate_or_url_references_are_rejected(ids):
    with pytest.raises(GenerationRejected):check(draft(ids=ids))


@pytest.mark.parametrize('text',['Visit https://evil.example','See www.evil.example','See evil.example','[click](https://evil.example)','<a href="x">x</a>','HTTPS://evil.example','ｈｔｔｐｓ：／／evil.example','See evil.भारत','h\u200bttps://evil.example','javascript:alert(1)',' '])
def test_model_links_markup_and_hidden_controls_are_rejected(text):
    with pytest.raises(GenerationRejected):check(draft(text))


@pytest.mark.parametrize('mutation',['topic','language','extra_url','missing_citations','unknown_field','oversize','duplicate_json_key','unbounded_nesting','total_length'])
def test_malformed_output_has_sanitized_errors(mutation):
    raw=draft('PRIVATE_SENTINEL')
    if mutation=='topic':raw['topic_id']='other'
    if mutation=='language':raw['response_language']='hi-en'
    if mutation=='extra_url':raw['claims'][0]['url']='https://evil.example'
    if mutation=='missing_citations':del raw['claims'][0]['source_ids']
    if mutation=='unknown_field':raw['status']='approved'
    if mutation=='oversize':raw='x'*16385
    if mutation=='duplicate_json_key':raw='{"topic_id":"synthetic-topic","topic_id":"other"}'
    if mutation=='unbounded_nesting':raw='['*2000+'0'+']'*2000
    if mutation=='total_length':raw['claims']=[{'text':'a'*500,'source_ids':['synthetic-card']}]*4
    with pytest.raises(GenerationRejected) as error:check(raw)
    assert 'PRIVATE_SENTINEL' not in str(error.value)


@pytest.mark.parametrize('mutation',['body','url','conflicted','withdrawn','expired','wrong_scope','duplicate_context','wrong_digest'])
def test_prepared_evidence_is_rechecked_before_use(mutation):
    prepared,record=context();today=TODAY
    if mutation=='body':record.body='Changed'
    if mutation=='url':record.source_url='https://example.org/other';record.review.content_digest=record.digest()
    if mutation=='conflicted':record.conflicted=True
    if mutation=='withdrawn':record.review=None
    if mutation=='expired':today+=timedelta(days=11)
    if mutation=='wrong_scope':prepared=replace(prepared,jurisdiction='other')
    if mutation=='duplicate_context':prepared=replace(prepared,evidence=prepared.evidence*2)
    if mutation=='wrong_digest':prepared=replace(prepared,record_digests=(('synthetic-card','0'*64),))
    with pytest.raises(GenerationRejected):check(draft(),prepared,record,today)


def test_existing_record_outside_prepared_topic_is_not_a_valid_citation():
    prepared,record=context();other=fixture_record();other.id='other';other.review.content_digest=other.digest()
    with pytest.raises(GenerationRejected,match='unknown_reference'):
        validate_references(json.dumps(draft(ids=['other'])),prepared,records=[record,other],admission=fixture_policy(),today=TODAY)


def test_reference_identity_does_not_claim_semantic_entailment():
    assert check(draft('A synthetic unsupported assertion.')).claims
    # Later meaning review is still required; this stage never renders an answer.


@pytest.mark.parametrize('language',['en','hi-en'])
def test_each_enabled_language_can_resolve_multiple_claims(language):
    prepared,record=context(language);raw=draft('Synthetic example' if language=='en' else 'Yeh synthetic misaal hai')
    raw['response_language']=language
    raw['claims'].append(dict(text='Another synthetic statement',source_ids=[record.id]))
    result=check(raw,prepared,record)
    assert result.language==language and len(result.claims)==2
