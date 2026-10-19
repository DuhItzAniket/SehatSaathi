# Scheme screening API

Phase 061 provides a stateless, session-owned information check. Phase 062 connects it to a guided assistant journey. Its API contract is generated into `docs/openapi.json` and the client types.

Phase 063 adds `document_checklist`: a nullable structured response field. A matching result includes dated, partial notes about the JSY and MCH cards named in the saved national guideline. Other results return null. This is a checklist of documents to ask about, not a complete current Uttar Pradesh requirements list. No accepted substitutes have been verified. See [the document source review](sources/JSY_DOCUMENT_REVIEW.md).

Every item has an ID and one or more `choices`; choices within an item are alternatives, each with its own label and `supports_answer` evidence. The current packet has one choice per item and makes no equivalence claim. `scope` is always `partial_source_notes`. Render the introduction, each choice's source and all limitations together. Do not turn these notes into eligibility fields or request document uploads/numbers. The clinical knowledge manifest and source of the screening predicate are unchanged.

## Guided assistant journey

Phase 064 adds nullable `application_guidance` for matching results only. It contains `scope: local_registration_help`, `channel: asha_in_person`, ordered steps with individual source evidence, and limitations. The UI offers **Where to get JSY registration help** as a disclosure. It directs the user to a local worker; it has no form or submission endpoint. See [the source and wording review](sources/JSY_APPLICATION_REVIEW.md). Source links are evidence links, not application destinations.

Choose **Find childbirth support**, or open it from a scheme-related reply. Phase 128 first asks where delivery care will happen and lists only admitted coverage for the explicit place. Choosing Uttar Pradesh shows the supported branch with its source limits; **Check JSY childbirth support** then starts screening with only that confirmed delivery state. An unsupported place gets a coverage-gap message before any personal screening questions. See [scheme discovery](SCHEME_DISCOVERY.md) for the catalogue API and its separate temporary session.

The assistant asks one necessary question at a time using explicit choices. **Not sure** stops without guessing; an unsupported situation ends the check without rejecting someone from the wider scheme. Source limits stay visible. The check uses buttons; typed or spoken answers, browsing area and device location are not converted into attributes.

Start again for another person or choose another place to clear all facts and return to discovery with no place selected. Closing, global clear, expiry or changing language clears this separate check and its temporary session. Changing language deliberately starts with no facts, as explained in the UI. The standalone screening API still accepts a complete explicit fact set and never inherits discovery state. See [the original interface review and browser evidence](evaluation/SCHEME_FLOW_REVIEW.md) and [phase 128 verification](SCHEME_DISCOVERY.md#verification-and-scope).

## Request

Create a session using `POST /api/sessions`. Send its ownership token in `Authorization: Bearer ...` when calling `POST /api/schemes/jsy-up-public/screen`. Use a new UUID for `request_id`. This example contains synthetic facts only:

```json
{
  "request_id": "ad1f4526-8d8a-4d74-875f-aa744e1ea401",
  "session_id": "REPLACE_WITH_OWNED_SESSION",
  "response_language": "en",
  "facts": {
    "delivery_state": "IN-UP",
    "pregnancy_delivery": true,
    "delivery_facility": "government_phc"
  }
}
```

`delivery_state` is `IN-UP`, `other`, null or omitted. `pregnancy_delivery` is a strict boolean, null or omitted. Facility values are `government_subcentre`, `government_phc`, `government_chc`, `government_fru`, `government_district_general_ward`, `government_state_general_ward`, `private`, `home`, `other`, null or omitted. Null/omitted means unknown. Do not guess government status or turn a generic “hospital” into a recognized facility. Do not send names, identity numbers, documents, exact addresses or additional medical facts. Unknown fields and invalid types return a sanitized 422 error.

## Response

| Status | Meaning |
| --- | --- |
| `potential_match` | Supplied facts match the published branch; local eligibility/payment still require confirmation. |
| `needs_information` | `missing_fields` identifies unanswered facts relevant to this branch. |
| `outside_supported_scope` | At least one supplied fact is outside this branch; not a rejection from JSY. |
| `unavailable` | No currently admitted rule; no source-backed screening result is returned. |

Responses include the request ID, scheme ID, digest-based rule version, language, display text, source evidence and limits. There is no payment amount or official-approval boolean. Render the text, limits and source together. Do not change `potential_match` to “eligible”.

Each request is complete on its own. Missing facts are never taken from previous calls. This read-only calculation has no application/payment side effect and keeps no idempotency record; retries count toward the session's shared request limit. A deleted or expired session fails ownership verification. No data goes to an external provider.

## Maintenance

Read [the source review](sources/JSY_RULE_ADMISSION.md) before edits. Update source evidence and permission scope first, then review every AST field and both language copies. Recompute `packet_digest` using `backend.app.scheme_screening.packet_digest` only after that review, record honest reviewer identity and a refresh window of at most 30 days. The current deadline is 3 November 2026. Keep legal effective dates separate from the maintenance window.

Run `python -m scripts.validate_scheme_admission` and `python scripts/verify.py`; restart the API with matching code/data. Inspect capabilities and exercise a synthetic request. Removing the review withdraws screening; test that the capability disappears and the endpoint returns `unavailable`. Preserve the old source drafts and their unresolved fields. Roll back with the phase commit, including its OpenAPI/client types and source/permission records.
