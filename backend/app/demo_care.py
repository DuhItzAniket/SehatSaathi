"""Bounded local navigation and explicitly requested adult information; no generation."""
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from uuid import uuid4

from backend.app.contracts import AnswerEnvelope, EvidenceItem, TurnRequest
from backend.app.emergency_navigation import normalize
from backend.app.hindi_preview import load_hindi

ROOT = Path(__file__).resolve().parents[2]
PACKET = Path('data/demo-care/answers.json')
REVIEW = Path('data/demo-care/review.json')
TOPICS = {
    'general information about fever in adults': 'fever',
    'adult fever information': 'fever',
    'badon ke bukhar ki aam jaankari': 'fever',
    'general information about cough in adults': 'cough',
    'adult cough information': 'cough',
    'badon ki khansi ki aam jaankari': 'cough',
}


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def load_care(root=ROOT, today: date | None = None):
    try:
        packet = json.loads((root/PACKET).read_text(encoding='utf-8'))
        review = json.loads((root/REVIEW).read_text(encoding='utf-8'))
        today = today or datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
        if not date.fromisoformat(packet['checked_on']) <= today <= date.fromisoformat(packet['refresh_by']):
            return None
        if (review['packet_digest'] != digest(packet) or review['method'] != 'ai_source_and_meaning_review'
                or review['clinical_approval'] is not False or review['native_speaker_approval'] is not False
                or review['scope'] != 'local_demo_navigation_and_requested_adult_information'):
            return None
        if set(packet['sources']) != {'fever', 'cough', 'medical'}:
            return None
        for key in ('hospital', 'medical', 'limits', 'map_limits', 'fever', 'cough'):
            expected = {'en', 'hi-en'} if key in ('fever', 'cough') else {'en', 'hi-en', 'kn'}
            if set(packet[key]) != expected or any(not isinstance(v, str) or not v.strip() or len(v) > 1600 for v in packet[key].values()):
                return None
        return packet
    except (OSError, ValueError, KeyError, TypeError):
        return None


def care_route(text: str, preview_route: str):
    value = normalize(text)
    if preview_route in {'emergencyNavigation', 'schemes', 'help', 'greeting'}:
        return None
    # Only whole, explicit adult-information requests return the self-care cards.
    # A symptom narrative, child question or medication request cannot select one.
    if value in TOPICS:
        return TOPICS[value]
    if preview_route == 'out_of_scope':
        return 'medical' if re.search(r'\b(medic\w*|diagnos\w*|prescri\w*|dose|dosage|dawa)\b', value) else None
    if re.search(r'\b(hospitals?|clinics?|aspatal|aspat[a]?al)\b', value) or 'ಆಸ್ಪತ್ರೆ' in value or 'अस्पताल' in value:
        return 'hospital'
    if preview_route == 'health' or any(word in value for word in ('बुखार', 'खाँसी', 'खांसी', 'दर्द', 'दवा', 'डॉक्टर', 'बीमारी')) or re.search(r'\b(medical|doctor|cough|khansi|fever|bukhar|headache|diabet\w*|pregnan\w*|baby|child|vomit\w*|diarrh\w*|injur\w*|bleed\w*|breath\w*|rash|dizzy|nausea|seizure|unconscious)\b', value):
        return 'medical'
    return None


def compose_care(request: TurnRequest, preview_route: str, kb_version: str) -> AnswerEnvelope | None:
    route = care_route(request.text, preview_route)
    if route is None:
        return None
    packet = load_care()
    if packet is None:
        return None
    language = request.response_language
    if language == 'hi':
        hindi = load_hindi()
        if not hindi or hindi[1]['care_parent_digest'] != digest(packet):
            return None
        # Hindi currently supports navigation, not translated adult self-care.
        packet = {**packet, **{key: {**packet[key], 'hi': value} for key, value in hindi[0]['care'].items()}}
    if language not in packet[route]:
        route = 'medical'
    text = packet[route][language]
    limitation = packet['map_limits' if route == 'hospital' else 'limits'][language]
    actions = ['open_hospital_search', 'open_emergency_help']
    if route == 'medical' and language in ('en', 'hi-en'):
        actions += ['ask_adult_fever', 'ask_adult_cough', 'open_health_directory']
    elif route == 'medical':
        actions += ['open_health_directory']
    evidence = []
    if route in packet['sources']:
        source = packet['sources'][route]
        evidence = [EvidenceItem(source_id=f'nhs-demo-{route}', **source,
            verified_at=packet['checked_on'], relationship='official_navigation' if route == 'medical' else 'supports_answer')]
    return AnswerEnvelope(request_id=request.request_id, turn_id=request.turn_id, session_id=request.session_id,
        answer_id=str(uuid4()), kb_version=kb_version, kind='answer' if route != 'medical' else 'insufficient_evidence',
        response_language=language, display_text=text,
        speech_text=text+' '+limitation if language == 'en' else None,
        speech_language='en-IN' if language == 'en' else None,
        evidence_items=evidence, limitations=[limitation], next_actions=actions)
