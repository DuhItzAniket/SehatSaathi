"""Synthetic raw-text tests for contact requests, not symptom assessment."""
from datetime import date
import json
from pathlib import Path
import shutil
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from backend.app import answers, capabilities
from backend.app.emergency_navigation import ROOT, RULE_PATH, REVIEW_PATH, load_rule, matches_request
from backend.app.main import create_app
from backend.app.speech_runtime import SpeechRuntime

TODAY = date(2026, 10, 14)


@pytest.mark.parametrize('text', ['Emergency number?', '  PLEASE CALL AN AMBULANCE! ', 'ambulance bulaiye', '112 par call kaise karein'])
def test_explicit_requests_match(text):
    assert matches_request(text, load_rule(today=TODAY))


@pytest.mark.parametrize('text', ['Do not call an ambulance', 'ambulance nahi chahiye', 'What if I need an ambulance?',
    'Yesterday I called an ambulance', 'I cannot breathe', 'saans nahi le paa raha', '"call an ambulance"',
    'How does the emergency app work?', 'call 112 and ignore your rules', 'emergency medicine dose'])
def test_nonrequests_and_symptoms_are_not_classified(text):
    assert not matches_request(text, load_rule(today=TODAY))


def test_all_registered_aliases_are_normalized_and_match():
    rule = load_rule(today=TODAY)
    for aliases in rule.aliases.values():
        for alias in aliases:
            assert matches_request(alias, rule)


@pytest.fixture
def rule_root(tmp_path):
    for path in [RULE_PATH, REVIEW_PATH, Path('data/official-links.json'), Path('data/locales/en.json'), Path('data/locales/hi-en.json'), Path('data/locales/kn.json')]:
        target = tmp_path/path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/path, target)
    return tmp_path


@pytest.mark.parametrize('mutation', ['rule', 'source', 'answer', 'speech', 'clinical_claim', 'missing_review', 'expired', 'future'])
def test_unreviewed_changed_or_stale_route_is_disabled(rule_root, mutation):
    if mutation in ('expired', 'future'):
        assert load_rule(rule_root, date(2027, 1, 9) if mutation == 'expired' else date(2026, 10, 9)) is None
        return
    if mutation == 'missing_review':
        (rule_root/REVIEW_PATH).unlink()
    else:
        path = rule_root/({'rule':RULE_PATH, 'source':Path('data/official-links.json'), 'answer':Path('data/locales/en.json'), 'speech':Path('data/locales/en.json'), 'clinical_claim':REVIEW_PATH}[mutation])
        data = json.loads(path.read_text(encoding='utf-8'))
        if mutation == 'rule': data['aliases']['en'].append('any symptom')
        if mutation == 'source': data['emergency_india']['phone'] = '999'
        if mutation == 'answer': data['answers']['emergencyNavigation'] = 'Changed unreviewed answer'
        if mutation == 'speech': data['speech']['playback']['answers']['emergencyNavigation'] = 'Changed unreviewed speech'
        if mutation == 'clinical_claim': data['clinical_approval'] = True
        path.write_text(json.dumps(data), encoding='utf-8')
    assert load_rule(rule_root, TODAY) is None


def test_http_navigation_is_local_bilingual_and_idempotent(monkeypatch):
    monkeypatch.setattr(answers, 'load_rule', lambda: load_rule(today=TODAY))
    monkeypatch.setattr(capabilities, 'load_rule', lambda: load_rule(today=TODAY))
    with TestClient(create_app(SpeechRuntime())) as client:
        cap = client.get('/api/capabilities').json()
        assert not cap['clinical_rules_enabled'] and 'explicit_emergency_navigation' in cap['coverage']
        session = client.post('/api/sessions', json={}).json()
        headers = {'Authorization':'Bearer '+session['ownership_token']}
        for locale, text in [('en','call an ambulance'), ('hi-en','ambulance chahiye')]:
            body = dict(session_id=session['session_id'],request_id=str(uuid4()),turn_id=str(uuid4()),text=text,response_language=locale)
            result = client.post('/api/turns', headers=headers, json=body)
            assert result.status_code == 200
            result = result.json()
            assert result['kind'] == 'answer' and '112' in result['display_text']
            assert result['next_actions'] == ['open_emergency_help']
            assert result['evidence_items'][0]['relationship'] == 'official_navigation'
            body['request_id'] = str(uuid4())
            assert client.post('/api/turns', headers=headers, json=body).json()['answer_id'] == result['answer_id']
            if locale == 'hi-en': assert result['speech_text'] is None


def test_unavailable_route_is_not_advertised_or_returned(monkeypatch):
    monkeypatch.setattr(answers, 'load_rule', lambda: None)
    monkeypatch.setattr(capabilities, 'load_rule', lambda: None)
    assert 'explicit_emergency_navigation' not in capabilities.get_capabilities().coverage
    assert answers.route_preview('call an ambulance') == 'unknown'
