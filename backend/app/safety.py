"""Reviewed structured safety policies; not a symptom detector or diagnosis."""
from dataclasses import dataclass
from datetime import date
import json
from pydantic import Field
from backend.app.contracts import StrictModel
from backend.app.knowledge import AdmissionPolicy, KnowledgeRecord
from backend.app.rules import Fact, Truth, evaluate, parse_rule


class SafetyPayload(StrictModel):
    expression: dict
    priority: int = Field(ge=0, le=100)
    response: str = Field(min_length=1, max_length=1800)


@dataclass(frozen=True)
class SafetyResult:
    status: str
    record_id: str | None = None
    response: str | None = None
    unresolved_fields: tuple[str, ...] = ()


class SafetyEngine:
    def __init__(self, records: list[KnowledgeRecord], admission: AdmissionPolicy):
        self.records, self.admission = records, admission

    def assess(self, facts: dict[str, Fact], *, jurisdiction: str, language: str, today: date) -> SafetyResult:
        records = [record for record in self.admission.admit(self.records, today)
                   if record.kind == 'urgent' and jurisdiction in record.jurisdictions and language in record.languages]
        if not records:
            return SafetyResult('unavailable')
        policies = []
        try:
            for record in records:
                payload = SafetyPayload.model_validate(json.loads(record.body))
                policies.append((payload.priority, record.id, payload.response, parse_rule(payload.expression)))
        except (ValueError, TypeError):
            return SafetyResult('unavailable')
        unresolved = []
        for _, record_id, response, rule in sorted(policies, key=lambda item: (-item[0],item[1])):
            decision = evaluate(rule, facts)
            if decision.truth == Truth.TRUE:
                return SafetyResult('matched', record_id, response, tuple(dict.fromkeys(unresolved)))
            if decision.truth == Truth.UNKNOWN:
                unresolved.extend(decision.missing)
        return SafetyResult('unresolved' if unresolved else 'no_match', unresolved_fields=tuple(dict.fromkeys(unresolved)))


def dispatch_safety(result: SafetyResult, ordinary_handler):
    """A matched or unresolved policy must be handled before ordinary answers."""
    if result.status in ('matched', 'unresolved'):
        return result
    return ordinary_handler()
