# First scheme rule: JSY public-facility information check

AI self-review by Codex on 10 October 2026, under the user's instruction to continue and act as reviewer. No independent, official or clinical approval is claimed.

**11 October update:** Phase 063 extends the digest-bound packet with two partial document notes and renews its AI review date while preserving the 3 November deadline. The predicate and its field evidence are unchanged. The historical phase 061 observations below describe its original scope; [JSY_DOCUMENT_REVIEW.md](JSY_DOCUMENT_REVIEW.md) records the later notes, separate legacy-source attribution and exclusions.

## Admission decision

Admit `jsy-up-public-v1` for comparison with published national criteria: a pregnant woman's delivery at one of the listed government facilities in Uttar Pradesh. This is a complete predicate for that bounded branch, not the complete JSY programme. The response is a possible match for information purposes; the health facility must confirm actual eligibility and payment. The original JSY v1/v2 drafts and unresolved branches remain inactive.

The rule does not make a benefit award or a rejection. Its three fields must be supplied explicitly. It does not extract pregnancy, location or facility from free text, voices or names. Missing answers stay unknown. A known mismatch stops further questions and returns `outside_supported_scope`, expressly saying this is not proof of ineligibility.

## Evidence actually inspected

- Re-read the saved [NHM JSY page](https://nhm.gov.in/nhm/index1.php?lang=1&level=3&lid=309&sublinkid=841), acquired 4 October. Verified its SHA-256 against the acquisition ledger. Inspected the LPS state list and government-facility row. The snapshot's footer says 24 September 2026; this is a website timestamp, not an effective policy date. The web search reader also exposed the matching substantive criteria on 10 October, but direct web retrieval timed out and Python retrieval failed. The saved source's date and digest were retained, not relabelled as newly downloaded.
- Read and downloaded the [7 February 2020 MoHFW parliamentary reply via PIB](https://www.pib.gov.in/PressReleasePage.aspx?PRID=1602361&lang=2&reg=48). It corroborates the government-facility branch and absence of age/parity conditions in LPS. It does not establish a new 2026 order or resolve the private-facility conflict. Exact download metadata and unsuccessful NHM refresh attempts are in [scheme061-acquisition.json](scheme061-acquisition.json). Downloaded HTML remains ignored under `data/raw/`.
- Read the [Bhadohi district health page](https://bhadohi.nic.in/health/) and its website policy. It describes JSY payments, but requires separate reproduction permission. No district-page prose or assets are shipped. Read the [Uttarakhand NHM page](https://nhm.uk.gov.in/scheme/mahatma-gandhi-national-rural-employment-guarantee-act/) as another comparison; its date range and private-facility wording do not settle the current complete rule. It is not an admitted source.
- Re-inspected the hash-verified NHM copyright-policy snapshot. Selected government-authored JSY web text is covered by the recorded attribution/non-misleading-use policy, excluding third-party material. Added only the selected public-facility scope to `permissions.json`. Every screening response with a valid packet carries the NHM attribution and source link. No PDF passages, artwork or signatures are redistributed.

## Field and output review

| Field or output | Decision and boundary |
| --- | --- |
| `delivery_state` | NHM lists Uttar Pradesh in LPS. The internal `IN-UP` label maps only that exact current name; no historical territory is remapped. `other` is outside this first branch. |
| `pregnancy_delivery` | Explicit yes/no for whether the question concerns a pregnant woman's delivery. It is not a diagnosis or a pregnancy test. False does not exclude other JSY situations from the programme. |
| `delivery_facility` | Six source-listed government types are supported. District/state hospitals require the general ward. Private, home, other and unknown are not silently converted to government facilities. |
| Age, parity, caste, income | Not requested for this branch. No legacy age-19 threshold is imported. No identity, bank or contact fields are accepted. |
| Positive result | Matches published criteria only; preserves the need for local confirmation and explicitly denies benefit approval. |
| Missing result | Lists only missing fields. Does not interpret missing data as false. |
| Outside-scope result | Does not return an ineligible decision. A known mismatch avoids asking additional personal questions. |
| Amounts and next steps | No money calculation, payment promise, application submission or document checklist. These require their own complete evidence. |

English and Roman Hinglish copy were AI-reviewed together. Both preserve the location/facility boundary, uncertainty, dated source and absence of official approval. No native-reader study is claimed. Speech is not returned by this endpoint; guided questions and their language packs belong to phase 062.

## Dates and implementation

Policy effective dates remain null. Approval on 10 October and refresh by 3 November 2026 are project review dates, not statutory validity dates. The refresh deadline preserves the original 30-day source recheck window. Source currentness beyond the saved publication and local implementation remain unconfirmed and are disclosed in each available response.

`data/schemes/` holds an immutable rule packet and its digest-bound AI review. It is a separate structured scheme registry, not an entry in the clinical/retrieval manifest. The existing AST evaluator supplies true/false/unknown semantics. Missing files, changed rule/source/copy/permission metadata, invalid structure or expired review withdraw the capability. Rebuild and restart for content updates; do not edit deployed inputs in place. `scripts/validate_scheme_admission.py` checks acquisition and permission ledger bindings, and local bytes when available. CI can check historical package integrity after expiry; runtime expiry still disables screening.

`POST /api/schemes/jsy-up-public/screen` requires an owned live session and shares the existing rate limiter, body-size limits, error sanitization and no-store response policy. It stores no screening facts. Repeated calls evaluate only their own facts. Clearing the session invalidates access. Capabilities advertise `jsy_up_public_screen_api` only while admission is valid; this does not advertise a completed chat flow. Automatic emergency assessment, medical answers and providers stay disabled.

## Verification and next phase

See [phase 061](../phases/061.md) for final executed counts and packaged-server results. Synthetic tests cover all six listed facilities, every missing-field combination, scope exclusions, strict input types, changed content, review boundaries, source/permission changes, language, ownership, no retained facts, session clearing and rate limits. They establish code behavior, not uptake, approval rates, legal accuracy or rural comprehension.

Next: phase 062 should offer one relevant question at a time, using explicit choices and an unknown option. It must preserve the bounded scope and reset facts when the person changes. The UI is not yet connected to this endpoint in phase 061.
