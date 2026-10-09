# AI emergency-policy review

Phase 058, 10 October 2026. Reviewer: Codex, AI self-review. Outcome: accepted for development only. This review makes no claim of clinical qualification, independence, native-user approval or permission to activate automatic emergency assessment.

## What was reviewed

Read the six scoped passages, their limitations, ten synthetic uncertainty questions, the current SafetyEngine and its tests. `policy-v1.json` proposes six interpretation outcomes. `review-058.json` binds that policy and the source packet by SHA-256 and records a finding for every question. Automated integrity checks enforce those bindings; they cannot establish clinical truth.

The original phase criterion required a qualified reviewer. The user requested AI self-review instead. This checkpoint follows that instruction and preserves the original criterion in the roadmap history. It does not fabricate a clinical reviewer identity or a source-release approval.

## Decisions

1. Check supported scope and interpretation quality first. A missing interpretation, unsupported locale/jurisdiction or incomplete transcript yields unavailability, not a negative clinical finding.
2. Treat inability expressions separately from symptom denial. Avoid global negation windows that can erase the next clause.
3. Keep each concern attached to its person, time and assertion. Family-member reports are relevant; the speaker is not always the patient.
4. Mark same-concern conflicts uncertain before applying action precedence. A separate reliable current report takes priority over denied or educational mentions.
5. Current reports expose manual help. Ambiguity/historical uncertainty exposes inability to assess and manual help. Do not collect a profile or present clarification as a prerequisite for accessing help.
6. A purely denied or educational mention can continue limited app help, but never produces an all-clear statement. A missing match cannot establish safety.
7. Do not auto-dial, transmit location, promise dispatch, provide unreviewed procedures or assign a clinical triage colour.

These are proposed engineering decisions. The official sources do not define this language policy. Roman-Hinglish examples and back-interpretations are AI-authored; they are not measured speech or language performance.

## Existing implementation gap

`backend/app/safety.py` consumes structured boolean facts. Its synthetic tests do not parse text, resolve negation or identify the person/time. There is no runtime loader for this draft. A `no_match` result from structured rules must not be presented as proof that a person is safe. Existing limited app-help responses and manual emergency help remain in place.

## Verification and next step

Full local checks passed with 165 backend and 32 frontend tests, contracts, source validators, TypeScript and build. New mutations reject stale packet/policy versions, incomplete case review, unknown decisions, fabricated clinical approval and accidental runtime approval.

Next: phase 059 creates separately authored, explicitly synthetic cases with expected outcomes against the frozen policy. It must report unresolved cases and distinguish structured-policy tests from a real natural-language detector. Phase 060 still requires its own source-admission and implementation evidence; this review alone cannot satisfy it.

## CI observation

Phase 057 run [37995452338](https://github.com/DuhItzAniket/SehatSaathi/actions/runs/37995452338) passed verification but failed while fetching base-image credentials from Docker Hub (`auth.docker.io`, HTTP 504). The container build and smoke test were not successful in that run. Phase 058 triggers a fresh complete workflow; its result must be checked separately.
