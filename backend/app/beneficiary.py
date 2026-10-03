"""Ephemeral, explicitly scoped facts for one person in a conversation."""
import secrets
from dataclasses import dataclass, field
from backend.app.rules import Decision, Fact, Truth


class ContextChanged(ValueError):
    pass


@dataclass
class BeneficiaryContext:
    id: str = field(default_factory=lambda: secrets.token_urlsafe(16))
    revision: int = 0
    facts: dict[str, Fact] = field(default_factory=dict)
    pending_field: str | None = None
    scope_id: str | None = None
    allowed_fields: frozenset[str] = frozenset()

    def check_revision(self, expected: int):
        if expected != self.revision:
            raise ContextChanged('beneficiary_changed')

    def begin_scope(self, scope_id: str, required_fields: set[str], expected: int):
        self.check_revision(expected)
        if not scope_id or len(required_fields) > 32:
            raise ValueError('invalid_scope')
        self.revision += 1
        self.scope_id = scope_id
        self.allowed_fields = frozenset(required_fields)
        self.facts.clear()
        self.pending_field = None

    def set_fact(self, name: str, value: Fact, expected: int):
        self.check_revision(expected)
        if name not in self.allowed_fields:
            raise ValueError('field_outside_scope')
        self.facts[name] = value.model_copy(deep=True)
        if self.pending_field == name:
            self.pending_field = None

    def ask_next(self, decision: Decision, expected: int) -> str | None:
        self.check_revision(expected)
        candidates = [name for name in decision.missing if name in self.allowed_fields]
        self.pending_field = candidates[0] if decision.truth == Truth.UNKNOWN and candidates else None
        return self.pending_field

    def change_person(self):
        self.id = secrets.token_urlsafe(16)
        self.revision += 1
        self.facts.clear()
        self.pending_field = None
        self.scope_id = None
        self.allowed_fields = frozenset()
