"""Bind the AI development review to its exact source packet and policy."""
from datetime import date
from hashlib import sha256
from pathlib import Path
from typing import Literal

from pydantic import Field
from scripts.validate_emergency_packet import ROOT, PACKET, Strict, validate_packet

POLICY = Path('docs/sources/emergency/policy-v1.json')
REVIEW = Path('docs/sources/emergency/review-058.json')


class Decision(Strict):
    id: str
    condition: str = Field(min_length=1)
    action: Literal['unavailable', 'show_manual_help', 'show_uncertainty', 'continue_limited_help']
    constraint: str = Field(min_length=1)


class Policy(Strict):
    id: Literal['emergency-policy-v1']
    version: Literal[1]
    status: Literal['inactive_draft']
    automatic_routing_enabled: Literal[False]
    packet_sha256: str = Field(pattern=r'^[a-f0-9]{64}$')
    precedence: list[str] = Field(min_length=1)
    decisions: list[Decision] = Field(min_length=1)
    interpretation_constraints: list[str] = Field(min_length=1)
    excluded: list[str] = Field(min_length=1)
    limits: list[str] = Field(min_length=1)


class Finding(Strict):
    case_id: str
    decision_id: str
    reason: str = Field(min_length=1)


class Review(Strict):
    id: Literal['emergency-ai-review-058']
    method: Literal['ai_self_review']
    reviewer: Literal['Codex']
    reviewed_on: str
    qualified_clinical_review: Literal[False]
    native_user_validation: Literal[False]
    decision: Literal['accepted_for_development_only']
    packet_sha256: str = Field(pattern=r'^[a-f0-9]{64}$')
    policy_sha256: str = Field(pattern=r'^[a-f0-9]{64}$')
    case_findings: list[Finding] = Field(min_length=1)
    unresolved: list[str] = Field(min_length=1)
    runtime_activation_approved: Literal[False]


def validate_review(root=ROOT):
    packet = validate_packet(root)
    policy = Policy.model_validate_json((root/POLICY).read_bytes())
    review = Review.model_validate_json((root/REVIEW).read_bytes())
    packet_digest = sha256((root/PACKET).read_bytes()).hexdigest()
    if packet_digest != policy.packet_sha256 or packet_digest != review.packet_sha256:
        raise ValueError('source packet changed since review')
    if sha256((root/POLICY).read_bytes()).hexdigest() != review.policy_sha256:
        raise ValueError('policy changed since review')
    date.fromisoformat(review.reviewed_on)
    ids = {d.id for d in policy.decisions}
    if len(ids) != len(policy.decisions) or set(policy.precedence) != ids or len(policy.precedence) != len(ids):
        raise ValueError('invalid decision precedence')
    cases = {c.id for c in packet.uncertainty_cases}
    if {f.case_id for f in review.case_findings} != cases or len(review.case_findings) != len(cases):
        raise ValueError('review must cover every uncertainty case exactly once')
    if any(f.decision_id not in ids for f in review.case_findings):
        raise ValueError('review references an unknown decision')
    return policy, review


if __name__ == '__main__':
    validate_review()
    print('Emergency AI review matches exact source and policy versions. No runtime activation approved.')
