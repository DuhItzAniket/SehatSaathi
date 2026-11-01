"""Check an already-running packaged server using public synthetic requests."""
import argparse
import json
import re
import time
import urllib.error
import urllib.request
from uuid import uuid4
from urllib.parse import urlparse
parser=argparse.ArgumentParser()
parser.add_argument('--url',default='http://127.0.0.1:8787')
args=parser.parse_args()
if urlparse(args.url).hostname not in ('127.0.0.1','localhost'):raise SystemExit('Smoke tests are limited to localhost.')
def get(path):
    return urllib.request.urlopen(args.url+path,timeout=3)
for attempt in range(20):
    try:
        with get('/api/health') as response:assert json.load(response)=={'status':'ok'}
        break
    except (OSError,AssertionError):
        if attempt==19:raise SystemExit('Server did not become healthy.')
        time.sleep(.5)
with get('/') as response:
    assert response.status==200 and 'text/html' in response.headers['content-type']
    assert "script-src 'self'" in response.headers['content-security-policy']
    assert response.headers['permissions-policy']=='camera=(), geolocation=(self), microphone=(self)'
    html=response.read().decode()
    assets=re.findall(r'(?:src|href)="(/assets/[^"<>]+)"',html)
assert assets,'Built entry assets were not found.'
for path in assets:
    with get(path) as response:assert response.status==200 and 'immutable' in response.headers['cache-control']
with get('/api/capabilities') as response:
    capabilities=json.load(response)
    assert capabilities['text_enabled'] and not capabilities['clinical_rules_enabled'] and not capabilities['transcription_enabled']
def post(path,body,token=None):
    headers={'Content-Type':'application/json'}
    if token:headers['Authorization']='Bearer '+token
    request=urllib.request.Request(args.url+path,data=json.dumps(body).encode(),headers=headers,method='POST')
    with urllib.request.urlopen(request,timeout=3) as response:
        assert response.headers['cache-control']=='no-store'
        return json.load(response)
session=post('/api/sessions',{})
screen=post('/api/schemes/jsy-up-public/screen',{
    'request_id':str(uuid4()),'session_id':session['session_id'],
    'facts':{'delivery_state':'IN-UP','pregnancy_delivery':True,'delivery_facility':'government_phc'},
},session['ownership_token'])
expected='potential_match' if 'jsy_up_public_screen_api' in capabilities['coverage'] else 'unavailable'
assert screen['status']==expected
if expected=='potential_match':
    checklist=screen['document_checklist']
    assert checklist['scope']=='partial_source_notes'
    assert [item['id'] for item in checklist['items']]==['jsy-card','mch-card']
    assert all(choice['evidence']['section'] and choice['evidence']['relationship']=='supports_answer'
        for item in checklist['items'] for choice in item['choices'])
    assert screen['application_guidance']['channel']=='asha_in_person'
    assert len(screen['application_guidance']['steps'])==2
else:
    assert screen['document_checklist'] is None
    assert screen['application_guidance'] is None
assert {item['id'] for item in capabilities['languages']} == {'en','hi-en','kn','hi'}
assert 'hi' not in capabilities['transcription_languages']
hindi=post('/api/turns',{
    'request_id':str(uuid4()),'turn_id':str(uuid4()),'session_id':session['session_id'],
    'response_language':'hi','text':'मेरे पास अस्पताल',
},session['ownership_token'])
assert hindi['response_language']=='hi' and hindi['speech_text'] is None
assert any('\u0900'<=ch<='\u097f' for ch in hindi['display_text'])
if 'demo_care_navigation' in capabilities['coverage']:
    assert 'open_hospital_search' in hindi['next_actions']
assert 'kn' not in capabilities['transcription_languages']
kannada=post('/api/turns',{
    'request_id':str(uuid4()),'turn_id':str(uuid4()),'session_id':session['session_id'],
    'response_language':'kn','text':'ನಮಸ್ಕಾರ',
},session['ownership_token'])
assert kannada['response_language']=='kn' and kannada['speech_text'] is None
assert any('\u0c80'<=ch<='\u0cff' for ch in kannada['display_text'])
kn_screen=post('/api/schemes/jsy-up-public/screen',{
    'request_id':str(uuid4()),'session_id':session['session_id'],'response_language':'kn',
    'facts':{'delivery_state':'IN-UP','pregnancy_delivery':True,'delivery_facility':'government_phc'},
},session['ownership_token'])
assert kn_screen['status']==expected and kn_screen['rule_version']==screen['rule_version']
assert any('\u0c80'<=ch<='\u0cff' for ch in kn_screen['display_text'])
for language in ('en','hi-en','kn'):
    # Use a separate synthetic session so discovery smoke checks do not exhaust the per-session limit.
    discovery_session=post('/api/sessions',{'response_language':language})
    body={'request_id':str(uuid4()),'session_id':discovery_session['session_id'],
        'response_language':language,'location':'IN-UP'}
    coverage=post('/api/schemes/childbirth/discover',body,discovery_session['ownership_token'])
    assert coverage['status']==('available' if expected=='potential_match' else 'unavailable')
    if coverage['status']=='available':
        assert len(coverage['items'])==1 and coverage['items'][0]['scheme_id']=='jsy-up-public-v1'
        assert coverage['items'][0]['rule_version']==screen['rule_version']
    elsewhere=post('/api/schemes/childbirth/discover',{**body,'request_id':str(uuid4()),'location':'other'},discovery_session['ownership_token'])
    assert elsewhere['status']=='no_coverage' and elsewhere['items']==[]
    delete=urllib.request.Request(args.url+'/api/sessions/'+discovery_session['session_id'],method='DELETE',headers={'Authorization':'Bearer '+discovery_session['ownership_token']})
    with urllib.request.urlopen(delete,timeout=3) as response:assert response.status==204
request=urllib.request.Request(args.url+'/api/sessions/'+session['session_id'],method='DELETE',headers={'Authorization':'Bearer '+session['ownership_token']})
with urllib.request.urlopen(request,timeout=3) as response:assert response.status==204
if 'demo_care_navigation' in capabilities['coverage']:
    care_session=post('/api/sessions',{})
    def ask_care(text):
        return post('/api/turns',{'request_id':str(uuid4()),'turn_id':str(uuid4()),
            'session_id':care_session['session_id'],'text':text,'response_language':'en'},care_session['ownership_token'])
    hospital=ask_care('Hospitals near me')
    assert 'open_hospital_search' in hospital['next_actions'] and hospital['evidence_items']==[]
    medical=ask_care('I have fever')
    assert 'ask_adult_fever' in medical['next_actions']
    fever=ask_care('General information about fever in adults')
    assert fever['evidence_items'][0]['source_id']=='nhs-demo-fever'
    assert fever['limitations'][0] in fever['speech_text']
    delete=urllib.request.Request(args.url+'/api/sessions/'+care_session['session_id'],method='DELETE',headers={'Authorization':'Bearer '+care_session['ownership_token']})
    with urllib.request.urlopen(delete,timeout=3) as response:assert response.status==204
for path in ('/api/missing','/.env'):
    try:get(path);raise AssertionError('Unexpected public route')
    except urllib.error.HTTPError as error:assert error.code==404
print('Packaged server smoke checks passed.')
