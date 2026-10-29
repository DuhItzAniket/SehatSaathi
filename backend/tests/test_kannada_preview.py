"""Synthetic cross-language regression; no participant or speech evidence."""
from datetime import date
import json
import shutil
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from backend.app import answers, capabilities, scheme_screening as screening
from backend.app.emergency_navigation import load_rule, matches_request
from backend.app.languages import PACKS, asr_hint, speech_answer
from backend.app.locale_preview import ROOT, ADMISSION, PACK, ALIASES, SCHEME, BOUND_PATHS, KN_UNAVAILABLE, validate_preview, translate_scheme
from backend.app.main import create_app
from backend.app.speech_runtime import SpeechRuntime

TODAY = date(2026, 10, 14)
MATCH = dict(delivery_state='IN-UP', pregnancy_delivery=True, delivery_facility='government_phc')


@pytest.fixture(autouse=True)
def freeze_review_dates(monkeypatch):
    original = screening.load_scheme
    monkeypatch.setattr(screening, 'load_scheme', lambda: original(today=TODAY))
    monkeypatch.setattr(capabilities, 'load_scheme', lambda: original(today=TODAY))
    monkeypatch.setattr(answers, 'load_rule', lambda: load_rule(today=TODAY))


CASES = [{}, {'delivery_state': 'IN-UP'}, {'pregnancy_delivery': True},
         {'delivery_state': 'IN-UP', 'pregnancy_delivery': True},
         *[{**MATCH, 'delivery_facility': facility} for facility in
           ('government_subcentre', 'government_phc', 'government_chc', 'government_fru',
            'government_district_general_ward', 'government_state_general_ward', 'private', 'home', 'other')],
         {**MATCH, 'delivery_state': 'other'}, {**MATCH, 'pregnancy_delivery': False}]


@pytest.mark.parametrize('facts', CASES)
def test_same_facts_produce_same_status_missing_fields_rule_and_sources_in_all_languages(facts):
    responses = [screening.screen(screening.ScreeningRequest(request_id=str(uuid4()), session_id='s'*24,
        response_language=locale, facts=screening.ScreeningFacts(**facts))) for locale in ('en', 'hi-en', 'kn')]
    english = responses[0]
    for response in responses[1:]:
        assert (response.status, response.missing_fields, response.rule_version, response.evidence_items) == (
            english.status, english.missing_fields, english.rule_version, english.evidence_items)
        assert response.display_text != english.display_text
        if response.document_checklist:
            assert [(i.id, [(c.id, c.evidence) for c in i.choices]) for i in response.document_checklist.items] == [
                (i.id, [(c.id, c.evidence) for c in i.choices]) for i in english.document_checklist.items]
            assert [(s.id, s.evidence) for s in response.application_guidance.steps] == [
                (s.id, s.evidence) for s in english.application_guidance.steps]
    assert any('\u0c80' <= ch <= '\u0cff' for ch in responses[-1].display_text)


@pytest.mark.parametrize('text', ['ತುರ್ತು ಸಹಾಯ ಬೇಡ', 'ನಿನ್ನೆ ಆಂಬುಲೆನ್ಸ್ ಬೇಕಿತ್ತು', '"112ಕ್ಕೆ ಕರೆ ಮಾಡಿ"',
                                 'ಉಸಿರಾಡಲು ಆಗುತ್ತಿಲ್ಲ', 'ಆಂಬುಲೆನ್ಸ್ ಬೇಕು ಎಂದು ಅವರು ಹೇಳಿದರು'])
def test_kannada_negation_quotes_history_and_symptoms_do_not_become_contact_requests(text):
    rule = load_rule(today=TODAY)
    assert not matches_request(text, rule)
    assert answers.route_preview(text) != 'emergencyNavigation'


def test_kannada_samples_and_explicit_contact_requests_have_local_answers_without_speech():
    for key, route in [('exampleHelp', 'help'), ('exampleHealth', 'health'), ('exampleSchemes', 'schemes')]:
        assert answers.route_preview(PACKS['kn']['ui'][key]) == route
    assert answers.route_preview('  ತುರ್ತು ಸಹಾಯ ಬೇಕು! ') == 'emergencyNavigation'
    for key in PACKS['kn']['answers']:
        assert speech_answer('kn', key) == (None, None)
    with pytest.raises(ValueError, match='asr_not_configured'):
        asr_hint('kn')


@pytest.fixture
def preview_root(tmp_path):
    for name in BOUND_PATHS | {ADMISSION, 'data/schemes/jsy-up-public-review-v1.json'}:
        dest = tmp_path/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/name, dest)
    return tmp_path


@pytest.mark.parametrize('mutation', ['pack', 'alias', 'scheme', 'missing_admission', 'clinical', 'speech', 'missing_binding'])
def test_runtime_admission_rejects_unreviewed_copy_and_false_capabilities(preview_root, mutation):
    path = preview_root/({'pack': PACK, 'alias': ALIASES, 'scheme': SCHEME}.get(mutation, ADMISSION))
    if mutation == 'missing_admission':
        path.unlink()
    else:
        raw = json.loads(path.read_text(encoding='utf-8'))
        if mutation == 'pack': raw['ui']['schemeUP'] = 'Changed state'
        if mutation == 'alias': raw[0]['answer_key'] = 'schemes'
        if mutation == 'scheme': raw['strings']['messages.potential_match'] = 'Guaranteed payment'
        if mutation == 'clinical': raw['clinical_approval'] = True
        if mutation == 'speech': raw['speech_enabled'] = True
        if mutation == 'missing_binding': raw['bindings'].pop(PACK)
        path.write_text(json.dumps(raw), encoding='utf-8')
    with pytest.raises((ValueError, OSError)):
        validate_preview(PACKS['kn'], preview_root)
    assert translate_scheme(screening.load_scheme().model_dump(), preview_root) is None


def test_translation_cannot_follow_a_different_parent_packet(preview_root):
    parent = screening.load_scheme().model_dump()
    assert translate_scheme(parent, preview_root)
    parent['rule']['children'][0]['value'] = 'IN-KA'
    assert translate_scheme(parent, preview_root) is None


@pytest.mark.parametrize('failure', ['parent', 'translation'])
def test_unavailable_is_kannada_without_scheme_evidence_or_hinglish_fallback(monkeypatch, failure):
    if failure == 'parent': monkeypatch.setattr(screening, 'load_scheme', lambda: None)
    else: monkeypatch.setattr(screening, 'translate_scheme', lambda packet: None)
    result = screening.screen(screening.ScreeningRequest(request_id=str(uuid4()), session_id='s'*24,
        response_language='kn', facts=screening.ScreeningFacts(**MATCH)))
    assert result.status == 'unavailable' and result.display_text == KN_UNAVAILABLE
    assert result.rule_version is None and not result.evidence_items and not result.missing_fields
    assert result.document_checklist is None and result.application_guidance is None


def test_real_api_preserves_language_ownership_and_empty_new_person_facts():
    with TestClient(create_app(SpeechRuntime())) as client:
        session = client.post('/api/sessions', json={'response_language': 'kn'}).json()
        headers = {'Authorization': 'Bearer '+session['ownership_token']}
        cap = client.get('/api/capabilities').json()
        assert {p['id'] for p in cap['languages']} == {'en', 'hi-en', 'kn', 'hi'}
        assert 'kn' not in cap['transcription_languages'] and not cap['clinical_rules_enabled']
        for key in ('exampleHelp', 'exampleHealth', 'exampleSchemes'):
            result = client.post('/api/turns', headers=headers, json={
                'request_id':str(uuid4()), 'turn_id':str(uuid4()), 'session_id':session['session_id'],
                'response_language':'kn', 'text':PACKS['kn']['ui'][key]}).json()
            assert result['response_language'] == 'kn' and result['speech_text'] is None
        url = '/api/schemes/jsy-up-public/screen'
        body = {'request_id':str(uuid4()), 'session_id':session['session_id'], 'response_language':'kn', 'facts':MATCH}
        assert client.post(url, json=body).status_code == 401
        matched = client.post(url, headers=headers, json=body).json()
        assert matched['status'] == 'potential_match' and 'ಮಂಜೂರಾತಿ ನೀಡುವುದಿಲ್ಲ' in matched['display_text']
        empty = client.post(url, headers=headers, json={**body, 'request_id':str(uuid4()), 'facts':{}}).json()
        assert empty['status'] == 'needs_information' and len(empty['missing_fields']) == 3
        assert client.delete('/api/sessions/'+session['session_id'], headers=headers).status_code == 204
        assert client.post(url, headers=headers, json=body).status_code == 401
