"""Synthetic situations exercise published-criteria matching, not benefit awards."""
from datetime import date
from itertools import combinations
import json
import shutil
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest
from backend.app import capabilities, scheme_screening as screening
from backend.app.main import create_app
from backend.app.speech_runtime import SpeechRuntime

TODAY = date(2026, 10, 10)
MATCH = dict(delivery_state='IN-UP', pregnancy_delivery=True, delivery_facility='government_phc')


@pytest.fixture(autouse=True)
def frozen_review(monkeypatch):
    original = screening.load_scheme
    monkeypatch.setattr(screening, 'load_scheme', lambda root=screening.ROOT, today=TODAY: original(root, today))
    monkeypatch.setattr(capabilities, 'load_scheme', lambda: original(today=TODAY))


def request(facts=None, language='en'):
    return screening.ScreeningRequest(request_id=str(uuid4()), session_id='s'*24,
        response_language=language, facts=screening.ScreeningFacts(**(MATCH if facts is None else facts)))


@pytest.mark.parametrize('facility', ['government_subcentre', 'government_phc', 'government_chc',
    'government_fru', 'government_district_general_ward', 'government_state_general_ward'])
def test_all_listed_public_facilities_match(facility):
    result = screening.screen(request({**MATCH, 'delivery_facility':facility}))
    assert result.status == 'potential_match' and result.missing_fields == []
    assert result.evidence_items[0].relationship == 'supports_answer'
    assert result.evidence_items[0].verified_at == '2026-10-04'
    assert 'does not approve' in result.display_text
    assert result.rule_version and len(result.rule_version) == 64


@pytest.mark.parametrize('missing', [list(c) for n in range(1,4) for c in combinations(screening.FIELDS,n)])
def test_each_missing_combination_stays_unknown(missing):
    result = screening.screen(request({k:v for k,v in MATCH.items() if k not in missing}))
    assert result.status == 'needs_information'
    assert result.missing_fields == missing


@pytest.mark.parametrize('changes', [{'delivery_state':'other'}, {'pregnancy_delivery':False},
    {'delivery_facility':'private'}, {'delivery_facility':'home'}, {'delivery_facility':'other'}])
def test_outside_branch_is_not_a_scheme_rejection(changes):
    result = screening.screen(request({**MATCH, **changes}))
    assert result.status == 'outside_supported_scope' and result.missing_fields == []
    assert 'does not mean the person is ineligible' in result.display_text


def test_known_outside_scope_does_not_request_unnecessary_personal_facts():
    result = screening.screen(request({'delivery_state':'other'}))
    assert result.status == 'outside_supported_scope' and not result.missing_fields


@pytest.mark.parametrize('facts', [{'pregnancy_delivery':'true'}, {'pregnancy_delivery':1},
    {'delivery_state':'Uttar Pradesh'}, {'delivery_facility':'hospital'}, {'aadhaar':'synthetic-private-id'},
    {'income':{'value':100,'unit':'INR'}}])
def test_no_coercion_free_text_or_unnecessary_attributes(facts):
    with pytest.raises(ValidationError): request(facts)


def test_hinglish_preserves_scope_uncertainty_and_no_approval():
    result = screening.screen(request(language='hi-en'))
    assert 'Uttar Pradesh' in result.display_text and 'manzoori nahi' in result.display_text
    assert '4 October 2026' in result.limitations[0]


@pytest.fixture
def packet_root(tmp_path):
    for path in (screening.PACKET_PATH, screening.REVIEW_PATH):
        target = tmp_path/path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(screening.ROOT/path, target)
    return tmp_path


@pytest.mark.parametrize('mutation', ['rule', 'copy', 'source', 'permission', 'missing_review',
    'approval_claim', 'missing_field_review', 'missing_language', 'expired', 'future', 'long_window', 'invalid_ast'])
def test_admission_rejects_unreviewed_or_invalid_packages(packet_root, mutation):
    if mutation in ('expired', 'future'):
        assert screening.load_scheme(packet_root, date(2026,11,4) if mutation=='expired' else date(2026,10,9)) is None
        return
    if mutation=='missing_review':
        (packet_root/screening.REVIEW_PATH).unlink()
    else:
        is_packet = mutation in ('rule','copy','source','permission','invalid_ast')
        path = packet_root/(screening.PACKET_PATH if is_packet else screening.REVIEW_PATH)
        raw = json.loads(path.read_text(encoding='utf-8'))
        if mutation=='rule': raw['rule']['children'][0]['value']='other'
        if mutation=='copy': raw['messages']['en']['potential_match']='Changed copy'
        if mutation=='source': raw['sources'][0]['sha256']='0'*64
        if mutation=='permission': raw['permission']='unknown'
        if mutation=='approval_claim': raw['official_approval']=True
        if mutation=='missing_field_review': raw['field_decisions'].pop('delivery_state')
        if mutation=='missing_language': raw['languages_reviewed']=['en']
        if mutation=='long_window': raw['refresh_by']='2027-10-10'
        if mutation=='invalid_ast': raw['rule']['op']='exec'
        path.write_text(json.dumps(raw), encoding='utf-8')
        if mutation=='invalid_ast':
            review_path=packet_root/screening.REVIEW_PATH
            review=json.loads(review_path.read_text(encoding='utf-8'))
            review['packet_digest']=screening.packet_digest(raw)
            review_path.write_text(json.dumps(review),encoding='utf-8')
    assert screening.load_scheme(packet_root) is None


def test_review_dates_are_inclusive(packet_root):
    assert screening.load_scheme(packet_root, date(2026,10,10))
    assert screening.load_scheme(packet_root, date(2026,11,3))


def test_invalid_package_removes_capability_and_returns_no_advice(monkeypatch):
    monkeypatch.setattr(screening, 'load_scheme', lambda:None)
    monkeypatch.setattr(capabilities, 'load_scheme', lambda:None)
    assert 'jsy_up_public_screen_api' not in capabilities.get_capabilities().coverage
    for language in ('en','hi-en'):
        result=screening.screen(request(language=language))
        assert result.status=='unavailable' and not result.evidence_items and result.rule_version is None


def test_http_ownership_privacy_reset_and_language():
    with TestClient(create_app(SpeechRuntime())) as client:
        session=client.post('/api/sessions',json={}).json()
        body=dict(request_id=str(uuid4()),session_id=session['session_id'],response_language='hi-en',facts=MATCH)
        url='/api/schemes/jsy-up-public/screen'
        assert client.post(url,json=body).status_code==401
        headers={'Authorization':'Bearer '+session['ownership_token']}
        response=client.post(url,headers=headers,json=body)
        assert response.status_code==200 and response.headers['cache-control']=='no-store'
        assert response.json()['status']=='potential_match' and response.json()['response_language']=='hi-en'
        assert response.json()['request_id']==body['request_id']
        # A fresh request carries no previous facts, even in the same session.
        empty=client.post(url,headers=headers,json={**body,'facts':{}}).json()
        assert empty['status']=='needs_information' and len(empty['missing_fields'])==3
        invalid=client.post(url,headers=headers,json={**body,'facts':{'aadhaar':'synthetic-secret'}})
        assert invalid.status_code==422 and 'synthetic-secret' not in invalid.text
        assert 'jsy_up_public_screen_api' in client.get('/api/capabilities').json()['coverage']
        assert not client.get('/api/capabilities').json()['clinical_rules_enabled']
        assert client.delete('/api/sessions/'+session['session_id'],headers=headers).status_code==204
        assert client.post(url,headers=headers,json=body).status_code==401


def test_http_rate_limit_applies():
    with TestClient(create_app(SpeechRuntime())) as client:
        session=client.post('/api/sessions',json={}).json()
        headers={'Authorization':'Bearer '+session['ownership_token']}
        body=dict(request_id=str(uuid4()),session_id=session['session_id'],facts={})
        responses=[client.post('/api/schemes/jsy-up-public/screen',headers=headers,json=body) for _ in range(11)]
        assert [r.status_code for r in responses]==[200]*10+[429]


@pytest.mark.parametrize('mutation', ['none', 'source_hash', 'permission_removed'])
def test_source_ledger_and_selected_permission_are_checked(packet_root,mutation):
    from scripts.validate_scheme_admission import validate
    for relative in ('docs/sources/acquired.json','docs/sources/permissions.json'):
        target=packet_root/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(screening.ROOT/relative,target)
    if mutation=='source_hash':
        path=packet_root/'docs/sources/acquired.json'
        raw=json.loads(path.read_text(encoding='utf-8'))
        next(a for a in raw['artifacts'] if a['id']=='nhm-jsy-landing-2026-10-04')['sha256']='0'*64
        path.write_text(json.dumps(raw),encoding='utf-8')
    if mutation=='permission_removed':
        path=packet_root/'docs/sources/permissions.json'
        raw=json.loads(path.read_text(encoding='utf-8'))
        raw['policies'][0]['selected_artifacts']=[a for a in raw['policies'][0]['selected_artifacts'] if a['id']!='nhm-jsy-landing-2026-10-04']
        path.write_text(json.dumps(raw),encoding='utf-8')
    if mutation=='none':
        assert validate(packet_root)
    else:
        with pytest.raises(ValueError):validate(packet_root)


@pytest.mark.parametrize('available', [True,False])
def test_scheme_chat_offer_follows_admission_without_inventing_facts(monkeypatch,available):
    from backend.app import answers
    from backend.app.contracts import TurnRequest
    monkeypatch.setattr(answers,'load_scheme',lambda:screening.load_scheme() if available else None)
    body=TurnRequest(request_id=str(uuid4()),turn_id=str(uuid4()),session_id='s'*24,text='JSY')
    result=answers.compose_local(body)
    assert answers.route_preview('JSY')=='schemes'
    assert result.next_actions==(['open_jsy_check'] if available else [])
    assert result.evidence_items[0].relationship=='official_navigation'
