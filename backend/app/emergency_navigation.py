"""Reviewed explicit contact requests only; this module does not assess symptoms."""
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
from typing import Literal
import unicodedata

from pydantic import Field
from backend.app.contracts import StrictModel

ROOT = Path(__file__).resolve().parents[2]
RULE_PATH = Path('data/rules/emergency-navigation-v1.json')
REVIEW_PATH = Path('data/rules/emergency-navigation-review-v1.json')


class NavigationRule(StrictModel):
    id: Literal['emergency-navigation-v1']
    purpose: Literal['explicit_contact_navigation']
    aliases: dict[str, list[str]]
    answer_key: Literal['emergencyNavigation']
    action: Literal['open_emergency_help']


class NavigationReview(StrictModel):
    method: Literal['ai_navigation_review']
    reviewer: Literal['Codex']
    clinical_approval: Literal[False]
    approved_on: str
    refresh_by: str
    content_digest: str = Field(pattern=r'^[a-f0-9]{64}$')


def normalize(value: str) -> str:
    value = ' '.join(unicodedata.normalize('NFC', value).casefold().split())
    return value.strip(' .!?')


def content_digest(rule, source, answers):
    body = {'rule': rule, 'source': source, 'answers': answers}
    return sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def load_rule(root=ROOT, today: date | None = None):
    """Missing, stale or changed review evidence disables this narrow route."""
    today = today or datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
    try:
        raw = json.loads((root/RULE_PATH).read_text(encoding='utf-8'))
        rule = NavigationRule.model_validate(raw)
        review = NavigationReview.model_validate_json((root/REVIEW_PATH).read_bytes())
        if not date.fromisoformat(review.approved_on) <= today <= date.fromisoformat(review.refresh_by):
            return None
        source = json.loads((root/'data/official-links.json').read_text(encoding='utf-8'))['emergency_india']
        packs = {tag: json.loads((root/f'data/locales/{tag}.json').read_text(encoding='utf-8'))
                 for tag in ('en', 'hi-en', 'kn')}
        answers = {tag: pack['answers'][rule.answer_key] for tag, pack in packs.items()}
        if packs['en']['speech']['playback']['answers'][rule.answer_key] != answers['en']:
            return None
        if source['phone'] != '112' or source['jurisdiction'] != 'India' or set(rule.aliases) != set(answers):
            return None
        if content_digest(raw, source, answers) != review.content_digest:
            return None
        for aliases in rule.aliases.values():
            if not aliases or len(set(aliases)) != len(aliases) or any(not alias or normalize(alias) != alias for alias in aliases):
                return None
        return rule
    except (OSError, ValueError, KeyError, TypeError):
        return None


def matches_request(text: str, rule: NavigationRule) -> bool:
    # Whole-message aliases avoid treating a negation, quotation or symptom as a request.
    normalized = normalize(text)
    return any(normalized in aliases for aliases in rule.aliases.values())
