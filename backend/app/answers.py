"""Local preview cards. This is a transparent keyword baseline, not trained NLU."""
import re
import json
from pathlib import Path
import unicodedata
from uuid import uuid4
from backend.app.capabilities import KB_VERSION
from backend.app.contracts import AnswerEnvelope, EvidenceItem, TurnRequest
from backend.app.languages import answer_text

_scheme = json.loads((Path(__file__).resolve().parents[2]/'data/official-links.json').read_text(encoding='utf-8'))['schemes']
SCHEME_SOURCE = EvidenceItem(
    source_id='myscheme-navigation', title=_scheme['title'], publisher=_scheme['publisher'],
    url=_scheme['url'], verified_at=_scheme['checked_on'], section='About and FAQs',
    relationship='official_navigation',
)


def route_preview(text: str) -> str:
    normalized = ' '.join(unicodedata.normalize('NFC', text).casefold().split())
    if re.search(r'\b(diagnos\w*|prescri\w*|dose|dosage|medicine|dawa|book appointment|submit application)\b', normalized):
        return 'out_of_scope'
    if re.search(r'\b(how.*work|kaise.*kaam|use.*app)\b', normalized):
        return 'help'
    if re.fullmatch(r'(hello|hi|hey|namaste)[!. ]*', normalized):
        return 'greeting'
    if re.search(r'\b(schemes?|yojana|sarkari|ayushman|pm-?jay)\b', normalized):
        return 'schemes'
    if re.search(r'\b(health|sehat|symptoms?|fever|bukhar|pain|dard)\b', normalized):
        return 'health'
    return 'unknown'


def compose_local(request: TurnRequest) -> AnswerEnvelope:
    route = route_preview(request.text)
    text = answer_text(request.response_language, route)
    kind = 'insufficient_evidence' if route in ('unknown', 'health') else 'out_of_scope' if route == 'out_of_scope' else 'answer'
    return AnswerEnvelope(
        request_id=request.request_id, turn_id=request.turn_id, session_id=request.session_id,
        answer_id=str(uuid4()), kb_version=KB_VERSION, kind=kind,
        response_language=request.response_language, display_text=text,
        # Only English app/help text currently has a matching draft speech string.
        speech_text=text if request.response_language == 'en' else None,
        speech_language='en-IN' if request.response_language == 'en' else None,
        evidence_items=[SCHEME_SOURCE] if route == 'schemes' else [],
        limitations=[answer_text(request.response_language, 'limit')],
    )
