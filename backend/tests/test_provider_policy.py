from datetime import timedelta
import pytest
from backend.app.provider_policy import ProviderApproval, ProviderDenied, ProviderPolicy, PublicTopic
from backend.tests.test_knowledge import TODAY, fixture_record, fixture_policy


def approval(purpose='transcription'):
    return ProviderApproval(provider='groq' if purpose=='transcription' else 'gemini',purpose=purpose,account_reference='synthetic-account',evidence_id='synthetic-preflight',reviewed_on=TODAY,expires_on=TODAY+timedelta(days=1),personal_audio_allowed=True,disclosure_version='synthetic-v1')


def test_default_and_untrusted_approvals_deny():
    for policy in (ProviderPolicy(),ProviderPolicy(approvals=[approval()],transcription_enabled=True)):
        with pytest.raises(ProviderDenied):policy.authorize_audio(consent=True,disclosure_version='synthetic-v1',today=TODAY)


@pytest.mark.parametrize('consent,version,today',[(False,'synthetic-v1',TODAY),(True,'old',TODAY),(True,'synthetic-v1',TODAY+timedelta(days=2))])
def test_audio_needs_current_preflight_and_specific_consent(consent,version,today):
    policy=ProviderPolicy(approvals=[approval()],trusted_evidence=['synthetic-preflight'],transcription_enabled=True)
    with pytest.raises(ProviderDenied):policy.authorize_audio(consent=consent,disclosure_version=version,today=today)


def test_generation_accepts_only_curated_topic_not_a_personal_question():
    record=fixture_record()
    topic=PublicTopic('example-topic','Explain the synthetic public example',(record.id,),'IN')
    policy=ProviderPolicy(approvals=[approval('public_generation')],trusted_evidence=['synthetic-preflight'],generation_enabled=True)
    kwargs=dict(language='en',topics={topic.id:topic},records=[record],admission=fixture_policy(),today=TODAY)
    payload=policy.prepare_public(topic.id,**kwargs)
    assert payload.canonical_question==topic.canonical_question
    with pytest.raises(ProviderDenied):policy.prepare_public('My personal health narrative',**kwargs)
    with pytest.raises(TypeError):policy.prepare_public(topic.id,raw_text='Private sentinel',**kwargs)
    record.body='Changed evidence'
    with pytest.raises(ProviderDenied):policy.prepare_public(topic.id,**kwargs)
