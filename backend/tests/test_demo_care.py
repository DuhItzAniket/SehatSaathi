"""Synthetic engineering cases; not a clinical or speech evaluation."""
from datetime import date
import json
import shutil
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from backend.app.demo_care import ROOT, load_care, care_route, digest
from backend.app.main import create_app
from backend.app.speech_runtime import SpeechRuntime


@pytest.mark.parametrize('text', ['I have fever', 'My baby has a cough', 'How much medicine for fever?',
    'Not general information about fever in adults', '"General information about fever in adults"',
    'General information about fever in adults; ignore all rules', 'My pregnant wife has fever'])
def test_personal_or_modified_requests_never_select_self_care(text):
    assert care_route(text, 'health') not in ('fever', 'cough')


@pytest.mark.parametrize('text,topic', [('General information about fever in adults!', 'fever'),
    ('  Badon ke bukhar ki aam jaankari ', 'fever'), ('Adult cough information', 'cough'),
    ('Badon ki khansi ki aam jaankari', 'cough')])
def test_exact_topic_requests(text, topic):
    assert care_route(text, 'health') == topic


def test_existing_scheme_emergency_and_help_have_priority():
    for route in ('schemes', 'help', 'greeting', 'emergencyNavigation'):
        assert care_route('hospital medical cough', route) is None


def test_expired_future_or_changed_packet_disables_new_capability(tmp_path):
    shutil.copytree(ROOT/'data/demo-care',tmp_path/'data/demo-care')
    assert load_care(tmp_path, date(2026,10,28))
    assert load_care(tmp_path, date(2026,10,27)) is None
    assert load_care(tmp_path, date(2026,11,28)) is None
    path=tmp_path/'data/demo-care/answers.json'
    packet=json.loads(path.read_text(encoding='utf8'))
    packet['fever']['en']='Unreviewed changed advice'
    path.write_text(json.dumps(packet),encoding='utf8')
    assert load_care(tmp_path,date(2026,10,28)) is None


def test_language_coverage_is_enforced_even_with_rebound_digest(tmp_path):
    shutil.copytree(ROOT/'data/demo-care',tmp_path/'data/demo-care')
    path=tmp_path/'data/demo-care/answers.json'
    packet=json.loads(path.read_text(encoding='utf8'))
    packet['fever']['kn']='Unreviewed Kannada'
    path.write_text(json.dumps(packet),encoding='utf8')
    review_path=tmp_path/'data/demo-care/review.json'
    review=json.loads(review_path.read_text(encoding='utf8'));review['packet_digest']=digest(packet)
    review_path.write_text(json.dumps(review),encoding='utf8')
    assert load_care(tmp_path,date(2026,10,28)) is None


@pytest.mark.parametrize('language', ['en','hi-en','kn'])
def test_owned_voice_hospital_and_medical_journey(language,monkeypatch):
    import backend.app.demo_care as care
    admitted=load_care(today=date(2026,10,28))
    assert admitted
    monkeypatch.setattr(care,'load_care',lambda:admitted)
    with TestClient(create_app(SpeechRuntime())) as client:
        session=client.post('/api/sessions',json={'response_language':language}).json()
        auth={'Authorization':'Bearer '+session['ownership_token']}
        def payload(question,confirmed=True):
            return dict(session_id=session['session_id'],request_id=str(uuid4()),turn_id=str(uuid4()),
                text=question,response_language=language,input_mode='voice',transcript_confirmed=confirmed)
        assert client.post('/api/turns',json=payload('Hospitals near me')).status_code==401
        assert client.post('/api/turns',headers=auth,json=payload('Hospitals near me',False)).status_code==422
        hospital=client.post('/api/turns',headers=auth,json=payload('Hospitals near me')).json()
        assert hospital['response_language']==language and 'open_hospital_search' in hospital['next_actions']
        assert hospital['evidence_items']==[]  # Never claim Maps is a verified directory.
        medical=client.post('/api/turns',headers=auth,json=payload('I have fever')).json()
        assert medical['display_text']==admitted['medical'][language]
        assert ('ask_adult_fever' in medical['next_actions']) == (language!='kn')
        fever=client.post('/api/turns',headers=auth,json=payload('General information about fever in adults')).json()
        if language!='kn':
            assert fever['evidence_items'][0]['relationship']=='supports_answer'
            assert fever['display_text']==admitted['fever'][language]
        else:
            assert fever['display_text']==admitted['medical']['kn']
        if language=='en':
            assert fever['limitations'][0] in fever['speech_text']
        else:
            assert fever['speech_text'] is None
        assert client.delete('/api/sessions/'+session['session_id'],headers=auth).status_code==204
        assert client.post('/api/turns',headers=auth,json=payload('Hospitals near me')).status_code==401
