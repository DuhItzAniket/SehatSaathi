"""Synthetic navigation requests; no applicant records or benefit decisions."""
from datetime import date
import json
import shutil
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from backend.app import scheme_discovery as discovery, scheme_screening as screening
from backend.app.main import create_app
from backend.app.speech_runtime import SpeechRuntime


@pytest.fixture(autouse=True)
def frozen_review(monkeypatch):
    original = screening.load_scheme
    monkeypatch.setattr(screening, 'load_scheme', lambda: original(today=date(2026, 10, 15)))
    return original


def request(location='IN-UP', language='en'):
    return discovery.DiscoveryRequest(request_id=str(uuid4()), session_id='s'*24,
        response_language=language, location=location)


@pytest.mark.parametrize('language', ['en', 'hi-en', 'kn', 'hi'])
def test_only_current_admitted_branch_is_listed_with_matching_evidence(language):
    response = discovery.discover(request(language=language))
    assert response.status == 'available' and len(response.items) == 1
    listing = response.items[0]
    result = screening.screen(screening.ScreeningRequest(request_id=str(uuid4()), session_id='s'*24,
        response_language=language, facts=screening.ScreeningFacts(delivery_state='IN-UP')))
    assert listing.scheme_id == result.scheme_id and listing.location == 'IN-UP'
    assert listing.rule_version == result.rule_version
    assert listing.evidence_items == result.evidence_items and listing.limitations == result.limitations
    assert result.missing_fields == ['pregnancy_delivery', 'delivery_facility']


@pytest.mark.parametrize('language', ['en', 'hi-en', 'kn', 'hi'])
def test_unlisted_place_is_empty_coverage_not_ineligibility(language):
    result = discovery.discover(request('other', language))
    assert result.status == 'no_coverage' and result.items == []
    assert not {'eligible', 'facts', 'decision', 'display_text'} & result.model_dump().keys()


@pytest.mark.parametrize('change', ['missing', 'changed', 'expired'])
def test_invalid_parent_never_appears_in_discovery(tmp_path, monkeypatch, change, frozen_review):
    from backend.app.scheme_screening import ROOT, PACKET_PATH, REVIEW_PATH
    for path in (PACKET_PATH, REVIEW_PATH):
        destination = tmp_path/path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/path, destination)
    if change == 'missing':
        (tmp_path/REVIEW_PATH).unlink()
    elif change == 'changed':
        packet = json.loads((tmp_path/PACKET_PATH).read_text(encoding='utf-8'))
        packet['rule']['children'][0]['value'] = 'other'
        (tmp_path/PACKET_PATH).write_text(json.dumps(packet), encoding='utf-8')
    monkeypatch.setattr(screening, 'load_scheme', lambda: frozen_review(tmp_path,
        date(2026, 11, 4) if change == 'expired' else date(2026, 10, 15)))
    result = discovery.discover(request())
    assert result.status == 'unavailable' and result.items == []


def test_missing_kannada_overlay_hides_only_that_language(monkeypatch):
    monkeypatch.setattr(screening, 'translate_scheme', lambda packet: None)
    assert discovery.discover(request(language='kn')).status == 'unavailable'
    assert discovery.discover(request()).status == 'available'


def test_screening_rechecks_admission_after_discovery(monkeypatch):
    assert discovery.discover(request()).status == 'available'
    monkeypatch.setattr(screening, 'load_scheme', lambda: None)
    result = screening.screen(screening.ScreeningRequest(request_id=str(uuid4()), session_id='s'*24,
        facts=screening.ScreeningFacts(delivery_state='IN-UP')))
    assert result.status == 'unavailable' and result.evidence_items == []


@pytest.mark.parametrize('extra', [{'location': None}, {'location': 'IN-KA'}, {'location': 1},
    {'location': 'Bengaluru'}, {'latitude': 12.97}, {'browsing_region': 'IN-KA'},
    {'facts': {'pregnancy_delivery': True}}, {'response_language': 'ta'}, {'request_id': 'not-a-uuid'}])
def test_http_rejects_unrecognized_or_personal_inputs(extra):
    with TestClient(create_app(SpeechRuntime())) as client:
        session = client.post('/api/sessions', json={}).json()
        body = {**request().model_dump(), 'session_id': session['session_id'], **extra}
        response = client.post('/api/schemes/childbirth/discover', json=body,
            headers={'Authorization': 'Bearer '+session['ownership_token']})
        assert response.status_code == 422
        assert 'latitude' not in response.text and 'Bengaluru' not in response.text


def test_http_ownership_no_store_no_fact_inference_and_deleted_session():
    with TestClient(create_app(SpeechRuntime())) as client:
        session = client.post('/api/sessions', json={}).json()
        stranger = client.post('/api/sessions', json={}).json()
        body = {**request(language='kn').model_dump(), 'session_id': session['session_id']}
        url = '/api/schemes/childbirth/discover'
        headers = {'Authorization': 'Bearer '+session['ownership_token']}
        assert client.post(url, json=body).status_code == 401
        assert client.post(url, json=body, headers={'Authorization': 'Bearer '+stranger['ownership_token']}).status_code == 401
        response = client.post(url, json=body, headers=headers)
        assert response.status_code == 200 and response.headers['cache-control'] == 'no-store'
        assert response.json()['request_id'] == body['request_id'] and response.json()['response_language'] == 'kn'
        empty = client.post('/api/schemes/jsy-up-public/screen', json={
            'request_id': str(uuid4()), 'session_id': session['session_id'], 'facts': {}}, headers=headers).json()
        assert empty['missing_fields'][0] == 'delivery_state'
        assert client.post(url, json={**body, 'location': 'other'}, headers=headers).json()['items'] == []
        client.delete('/api/sessions/'+session['session_id'], headers=headers)
        assert client.post(url, json=body, headers=headers).status_code == 401


def test_http_rate_limit_applies_to_discovery():
    with TestClient(create_app(SpeechRuntime())) as client:
        session = client.post('/api/sessions', json={}).json()
        headers = {'Authorization': 'Bearer '+session['ownership_token']}
        body = {**request('other').model_dump(), 'session_id': session['session_id']}
        statuses = [client.post('/api/schemes/childbirth/discover', json=body, headers=headers).status_code for _ in range(15)]
        assert 429 in statuses
