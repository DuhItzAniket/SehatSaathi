"""Local preview cards. This is a transparent keyword baseline, not trained NLU."""
import re
import json
from pathlib import Path
import unicodedata
from uuid import uuid4
from backend.app.capabilities import KB_VERSION
from backend.app.contracts import AnswerEnvelope, EvidenceItem, TurnRequest
from backend.app.languages import answer_text, speech_answer, PREVIEW_ALIASES
from backend.app.emergency_navigation import load_rule, matches_request, normalize
from backend.app.scheme_screening import load_scheme
from backend.app.demo_care import compose_care
from backend.app.hindi_preview import load_hindi

_scheme = json.loads((Path(__file__).resolve().parents[2]/'data/official-links.json').read_text(encoding='utf-8'))['schemes']
SCHEME_SOURCE = EvidenceItem(
    source_id='myscheme-navigation', title=_scheme['title'], publisher=_scheme['publisher'],
    url=_scheme['url'], verified_at=_scheme['checked_on'], section='About and FAQs',
    relationship='official_navigation',
)
_emergency = json.loads((Path(__file__).resolve().parents[2]/'data/official-links.json').read_text(encoding='utf-8'))['emergency_india']
EMERGENCY_SOURCE = EvidenceItem(
    source_id='mha-emergency-navigation', title=_emergency['title'], publisher=_emergency['publisher'],
    url=_emergency['url'], verified_at=_emergency['checked_on'], section='Emergency Response Support System',
    relationship='official_navigation',
)


def route_preview(text: str) -> str:
    navigation = load_rule()
    hindi = load_hindi()
    hindi_contact = hindi and normalize(text) in [normalize(alias) for alias in hindi[0]['emergency_aliases']]
    if navigation and (matches_request(text, navigation) or hindi_contact):
        return navigation.answer_key
    for aliases in PREVIEW_ALIASES.values():
        for alias in aliases:
            if normalize(text) == normalize(alias.text):
                return alias.answer_key
    normalized = ' '.join(unicodedata.normalize('NFC', text).casefold().split())
    if re.search(r'\b(diagnos\w*|prescri\w*|dose|dosage|medicine|dawa|book appointment|submit application)\b', normalized):
        return 'out_of_scope'
    if re.search(r'\b(how.*work|kaise.*kaam|use.*app)\b', normalized):
        return 'help'
    if re.fullmatch(r'(hello|hi|hey|namaste)[!. ]*', normalized):
        return 'greeting'
    if re.search(r'\b(schemes?|yojana|sarkari|ayushman|pm-?jay|jsy|janani suraksha)\b', normalized):
        return 'schemes'
    if re.search(r'\b(health|sehat|symptoms?|fever|bukhar|pain|dard)\b', normalized):
        return 'health'
    return 'unknown'


def compose_local(request: TurnRequest) -> AnswerEnvelope:
    route = route_preview(request.text)
    care = compose_care(request, route, KB_VERSION)
    if care is not None:
        return care
    text = answer_text(request.response_language, route)
    spoken_text, spoken_language = speech_answer(request.response_language, route)
    kind = 'insufficient_evidence' if route in ('unknown', 'health') else 'out_of_scope' if route == 'out_of_scope' else 'answer'
    return AnswerEnvelope(
        request_id=request.request_id, turn_id=request.turn_id, session_id=request.session_id,
        answer_id=str(uuid4()), kb_version=KB_VERSION, kind=kind,
        response_language=request.response_language, display_text=text,
        speech_text=spoken_text, speech_language=spoken_language,
        evidence_items=[SCHEME_SOURCE] if route == 'schemes' else [EMERGENCY_SOURCE] if route == 'emergencyNavigation' else [],
        limitations=[answer_text(request.response_language, 'limit')],
        next_actions=['open_emergency_help'] if route == 'emergencyNavigation' else
            ['open_jsy_check'] if route == 'schemes' and load_scheme() else [],
    )
