"""Bounded, deterministic scheme expressions. No evaluation of executable text."""
from dataclasses import dataclass
from enum import Enum
from typing import Literal
from pydantic import Field, model_validator
from backend.app.contracts import StrictModel

Scalar = str | int | bool


class Fact(StrictModel):
    value: Scalar
    unit: str | None = None

    @model_validator(mode='after')
    def units(self):
        if (type(self.value) is int) != bool(self.unit):
            raise ValueError('numeric_values_require_units')
        return self


class Rule(StrictModel):
    op: Literal['all', 'any', 'not', 'eq', 'in', 'gte', 'lte']
    children: list['Rule'] = Field(default_factory=list, max_length=32)
    field: str | None = Field(default=None, pattern=r'^[a-z][a-z0-9_]{0,49}$')
    value: Scalar | list[Scalar] | None = None
    unit: str | None = None

    @model_validator(mode='after')
    def shape(self):
        if self.op in ('all', 'any', 'not'):
            if not self.children or (self.op == 'not' and len(self.children) != 1) or self.field is not None or self.value is not None or self.unit is not None:
                raise ValueError('invalid_boolean_rule')
        else:
            if self.children or not self.field or self.value is None:
                raise ValueError('invalid_leaf')
            values = self.value if isinstance(self.value, list) else [self.value]
            if (self.op == 'in') != isinstance(self.value, list) or not values or len(values) > 100:
                raise ValueError('invalid_membership')
            if len({type(value) for value in values}) != 1:
                raise ValueError('mixed_value_types')
            if self.op in ('gte', 'lte') and type(self.value) is not int:
                raise ValueError('ordered_comparison_requires_integer')
            if (type(values[0]) is int) != bool(self.unit):
                raise ValueError('invalid_rule_unit')
        return self


def parse_rule(raw: dict) -> Rule:
    pending = [(raw, 1)]
    count = 0
    while pending:
        node, depth = pending.pop()
        count += 1
        if count > 100 or depth > 12 or not isinstance(node, dict):
            raise ValueError('rule_complexity_limit')
        children = node.get('children', [])
        if not isinstance(children, list):
            raise ValueError('invalid_children')
        pending.extend((child, depth + 1) for child in children)
    return Rule.model_validate(raw)


class Truth(str, Enum):
    TRUE = 'true'
    FALSE = 'false'
    UNKNOWN = 'unknown'


@dataclass(frozen=True)
class Decision:
    truth: Truth
    missing: tuple[str, ...] = ()


def evaluate(rule: Rule, facts: dict[str, Fact]) -> Decision:
    if rule.op in ('all', 'any', 'not'):
        children = [evaluate(child, facts) for child in rule.children]
        if rule.op == 'not':
            child = children[0]
            return Decision({Truth.TRUE:Truth.FALSE, Truth.FALSE:Truth.TRUE, Truth.UNKNOWN:Truth.UNKNOWN}[child.truth], child.missing)
        decisive = Truth.FALSE if rule.op == 'all' else Truth.TRUE
        if any(child.truth == decisive for child in children):
            return Decision(decisive)
        if any(child.truth == Truth.UNKNOWN for child in children):
            return Decision(Truth.UNKNOWN, tuple(dict.fromkeys(field for child in children for field in child.missing)))
        return Decision(Truth.TRUE if rule.op == 'all' else Truth.FALSE)
    fact = facts.get(rule.field)
    values = rule.value if isinstance(rule.value, list) else [rule.value]
    if fact is None or type(fact.value) is not type(values[0]) or fact.unit != rule.unit:
        return Decision(Truth.UNKNOWN, (rule.field,))
    if rule.op == 'eq':
        result = fact.value == rule.value
    elif rule.op == 'in':
        result = fact.value in rule.value
    elif rule.op == 'gte':
        result = fact.value >= rule.value
    else:
        result = fact.value <= rule.value
    return Decision(Truth.TRUE if result else Truth.FALSE)
