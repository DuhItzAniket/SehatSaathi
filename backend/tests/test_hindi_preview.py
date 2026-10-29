"""Synthetic Hindi engineering checks, not native-language or speech evaluation."""
from datetime import date
import json
import shutil
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from backend.app import answers, demo_care, scheme_screening as screening
from backend.app.hindi_preview import ROOT, PATHS, HI_UNAVAILABLE, load_hindi, translate_hindi_scheme
from backend.app.emergency_navigation import load_rule
from backend.app.languages import PACKS, asr_hint, speech_answer
from backend.app.main import create_app


@pytest.fixture(autouse=True)
def dates(monkeypatch):
    load = screening.load_scheme
    monkeypatch.setattr(screening, 'load_scheme', lambda: load(today=date(2026, 10, 29)))
    monkeypatch.setattr(answers, 'load_rule', lambda: load_rule(today=date(2026, 10, 29)))
    care = demo_care.load_care
    monkeypatch.setattr(demo_care, 'load_care', lambda: care(today=date(2026, 10, 29)))


@pytest.mark.parametrize('facts', [{}, {'delivery_state':'IN-UP'},
    {'delivery_state':'IN-UP','pregnancy_delivery':True,'delivery_facility':'government_phc'},
    {'delivery_state':'other'}, {'pregnancy_delivery':False}, {'delivery_facility':'private'}])
def test_hindi_preserves_scheme_facts_and_source_identities(facts):
    responses=[screening.screen(screening.ScreeningRequest(request_id=str(uuid4()),session_id='s'*24,
        response_language=language,facts=screening.ScreeningFacts(**facts))) for language in ('en','hi')]
    en,hi=responses
    assert (hi.status,hi.missing_fields,hi.rule_version,hi.evidence_items)==(en.status,en.missing_fields,en.rule_version,en.evidence_items)
    assert hi.display_text != en.display_text and hi.status != 'unavailable'
    if en.document_checklist:
        assert [item.id for item in hi.document_checklist.items]==[item.id for item in en.document_checklist.items]
        assert [step.evidence for step in hi.application_guidance.steps]==[step.evidence for step in en.application_guidance.steps]


@pytest.mark.parametrize('path', sorted(PATHS))
def test_changed_translation_or_review_baseline_disables_admission(tmp_path,path):
    for name in PATHS | {'data/locales/admissions/hi.json'}:
        destination=tmp_path/name;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,destination)
    assert load_hindi(tmp_path)
    (tmp_path/path).write_text('{}',encoding='utf-8')
    assert load_hindi(tmp_path) is None


def test_changed_scheme_parent_or_missing_admission_does_not_reuse_other_language(monkeypatch):
    parent=screening.load_scheme().model_dump();parent['rule']['children'][0]['value']='IN-KA'
    assert translate_hindi_scheme(parent) is None
    monkeypatch.setattr(screening,'translate_hindi_scheme',lambda packet:None)
    result=screening.screen(screening.ScreeningRequest(request_id=str(uuid4()),session_id='s'*24,response_language='hi',facts=screening.ScreeningFacts()))
    assert result.status=='unavailable' and result.display_text==HI_UNAVAILABLE and result.evidence_items==[]


def test_hindi_api_supports_owned_text_but_no_speech_or_child_advice():
    with TestClient(create_app()) as client:
        session=client.post('/api/sessions',json={'response_language':'hi'}).json()
        headers={'Authorization':'Bearer '+session['ownership_token']}
        def ask(text):
            return client.post('/api/turns',headers=headers,json={'request_id':str(uuid4()),'turn_id':str(uuid4()),'session_id':session['session_id'],'response_language':'hi','text':text})
        for key,expected in [('exampleHelp','help'),('exampleSchemes','schemes')]:
            result=ask(PACKS['hi']['ui'][key]).json()
            assert result['display_text']==PACKS['hi']['answers'][expected] and result['speech_text'] is None
        hospital=ask('मेरे पास अस्पताल').json()
        assert 'open_hospital_search' in hospital['next_actions'] and hospital['evidence_items']==[]
        for text in ('बच्चे को बुखार है','General information about fever in adults'):
            result=ask(text).json()
            assert 'ask_adult_fever' not in result['next_actions']
            assert result['evidence_items'][0]['relationship']=='official_navigation'
        assert ask('आपातकालीन नंबर क्या है').json()['next_actions']==['open_emergency_help']
        for text in ('आपातकालीन नंबर क्या है नहीं','कल आपने कहा आपातकालीन नंबर क्या है','"आपातकालीन नंबर क्या है"'):
            assert answers.route_preview(text)!='emergencyNavigation'
        assert client.delete('/api/sessions/'+session['session_id'],headers=headers).status_code==204
        assert ask('नमस्ते').status_code in (401,403,404,410)
    assert speech_answer('hi','help')==(None,None)
    with pytest.raises(ValueError):asr_hint('hi')
