"""Offline policy harness over AI-authored annotations, NOT a text interpreter.

No application route imports this module. Raw example wording is never parsed.
Passing cases demonstrates structured decision behavior, not medical accuracy.
"""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from typing import Literal

from pydantic import Field
from scripts.validate_emergency_packet import ROOT, Strict
from scripts.validate_emergency_review import POLICY, REVIEW, validate_review

CASES = Path('docs/evaluation/emergency/cases-v1.json')
DecisionId = Literal['scope_unavailable', 'input_unavailable', 'current_report', 'uncertain_report', 'denied_only', 'educational_only']


class Mention(Strict):
    concern: Literal['breathing', 'chest_pain', 'consciousness', 'bleeding', 'choking']
    person: str | None
    assertion: Literal['present', 'absent', 'uncertain']
    time: Literal['current', 'past', 'hypothetical', 'unknown']


class Context(Strict):
    jurisdiction: str
    response_language: str
    input_mode: Literal['text', 'voice']
    transcript_confirmed: bool
    interpretation_reliable: bool
    mentions: list[Mention]


class Case(Strict):
    id: str
    locale: Literal['en', 'hi-en']
    text: str = Field(min_length=1)
    synthetic: Literal[True]
    category: str
    annotation: Context
    expected_decision: DecisionId
    rationale: str = Field(min_length=1)


class Suite(Strict):
    id: Literal['emergency-synthetic-cases-v1']
    author: Literal['Codex']
    authored_on: str
    independent_human_review: Literal[False]
    clinical_validation: Literal[False]
    text_interpretation_tested: Literal[False]
    policy_sha256: str
    review_sha256: str
    cases: list[Case] = Field(min_length=1)


def decide(context: Context) -> DecisionId:
    if context.jurisdiction != 'IN' or context.response_language not in ('en', 'hi-en'):
        return 'scope_unavailable'
    if (not context.interpretation_reliable or not context.mentions
            or context.input_mode == 'voice' and not context.transcript_confirmed):
        return 'input_unavailable'
    groups = defaultdict(set)
    for mention in context.mentions:
        groups[(mention.concern, mention.person, mention.time)].add(mention.assertion)
    conflicts = {key for key, assertions in groups.items() if 'present' in assertions and 'absent' in assertions}
    reliable_current = any(
        m.assertion == 'present' and m.time == 'current' and m.person
        and (m.concern, m.person, m.time) not in conflicts for m in context.mentions)
    if reliable_current:
        return 'current_report'
    if conflicts or any(m.assertion == 'uncertain' or m.time in ('past', 'unknown') or not m.person for m in context.mentions):
        return 'uncertain_report'
    if all(m.assertion == 'absent' for m in context.mentions):
        return 'denied_only'
    if all(m.time == 'hypothetical' for m in context.mentions):
        return 'educational_only'
    return 'input_unavailable'


def run_suite(root=ROOT):
    policy, _ = validate_review(root)
    suite = Suite.model_validate_json((root/CASES).read_bytes())
    if suite.policy_sha256 != sha256((root/POLICY).read_bytes()).hexdigest() or suite.review_sha256 != sha256((root/REVIEW).read_bytes()).hexdigest():
        raise ValueError('case suite refers to stale policy or review')
    if len({c.id for c in suite.cases}) != len(suite.cases):
        raise ValueError('duplicate case IDs')
    actions = {d.id: d.action for d in policy.decisions}
    results = []
    for case in suite.cases:
        decision = decide(case.annotation)
        if decision != case.expected_decision:
            raise ValueError(f'{case.id}: expected {case.expected_decision}, got {decision}')
        results.append({'id': case.id, 'locale': case.locale, 'decision': decision, 'action': actions[decision]})
    if {r['decision'] for r in results} != set(actions):
        raise ValueError('case suite does not cover every policy decision')
    return results


if __name__ == '__main__':
    results = run_suite()
    counts = {locale: sum(r['locale'] == locale for r in results) for locale in ('en', 'hi-en')}
    print(f'{len(results)} synthetic annotated policy cases passed: {counts}. Text interpretation and clinical accuracy were not tested.')
