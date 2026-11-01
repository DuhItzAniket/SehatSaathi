from datetime import datetime, timezone
from uuid import uuid4
import pytest
from scripts.demo_cloud import environment, EXPIRY
from backend.app.budget import BudgetLedger
from backend.app.speech_runtime import SpeechRuntime

NOW = datetime(2026,11,2,tzinfo=timezone.utc)


def fixture(root):
    (root/'.env').write_text('GROQ_API_KEY=gsk_synthetic_example_only')
    folder=root/'docs/evaluation';folder.mkdir(parents=True)
    (folder/'GROQ_DEMO_SPEECH.md').write_text('Synthetic operator decision')


def test_explicit_setup_preserves_budget_across_restart_and_checks_evidence(tmp_path,monkeypatch):
    fixture(tmp_path)
    config=environment(tmp_path,now=NOW)
    ledger=BudgetLedger(tmp_path/'work/groq-demo-speech.sqlite')
    for _ in range(49):ledger.reserve(str(uuid4()),{'groq_requests':1,'groq_audio_seconds':30},NOW)
    assert environment(tmp_path,now=NOW)==config
    for key,value in config.items():monkeypatch.setenv(key,value)
    monkeypatch.setattr('backend.app.speech_runtime.decoder_available',lambda:True)
    runtime=SpeechRuntime.from_environment()
    runtime.clock=lambda:NOW
    assert runtime.available()
    (tmp_path/'docs/evaluation/GROQ_DEMO_SPEECH.md').write_text('Changed synthetic decision')
    assert not SpeechRuntime.from_environment().available()
    ledger.reserve(str(uuid4()),{'groq_requests':1,'groq_audio_seconds':30},NOW)
    with pytest.raises(ValueError,match='exhausted'):environment(tmp_path,now=NOW)


def test_expired_demo_never_arms_or_calls_provider(tmp_path):
    fixture(tmp_path)
    with pytest.raises(ValueError,match='expired'):environment(tmp_path,now=EXPIRY)
    assert not (tmp_path/'work').exists()
