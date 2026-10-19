# Find scheme checks by delivery location

Phase 128, completed 19 October 2026. This catalogue covers the single admitted JSY Uttar Pradesh government-facility branch. It helps someone find the supported check before answering personal questions.

## Journey and location boundaries

Choose **Find childbirth support** on the home screen or in the scheme reply. The assistant asks **In which state is the delivery care?** Nothing is selected and no discovery request runs until the user chooses a place.

- **Uttar Pradesh** lists the admitted check, its source evidence and limits. **Check JSY childbirth support** explicitly starts screening with only `delivery_state: IN-UP`. Pregnancy/delivery and facility choices are still separate questions.
- **Another state or place** explains that this app has no check for that place yet. It makes no eligibility decision and asks no personal screening questions.
- **Not sure** makes no request and offers a way to choose again.
- **Choose another place** and **Start again for another person** discard every screening answer and return to an unselected place question.

Browsing area, device location and language suggestions never supply scheme facts. Someone browsing Karnataka can choose Uttar Pradesh delivery care. Changing browsing area preserves an active check; changing language starts discovery afresh. Close, global clear, expiry and unmount cancel pending work. A later response cannot restore an old person's check.

English, Hinglish and Kannada use the same canonical choices. The seven new interface strings have an explicitly labelled AI meaning comparison in [the Kannada review addendum](evaluation/KANNADA_LANGUAGE_REVIEW.md). No native-reader, clinical or government approval is claimed.

## API contract

`POST /api/schemes/childbirth/discover` requires an owned session and its bearer token, with the existing request boundary and shared session rate limit. The body contains:

| Field | Accepted value |
| --- | --- |
| `request_id` | A fresh UUID |
| `session_id` | The owned session ID |
| `response_language` | `en`, `hi-en` or `kn` (defaults to `en`) |
| `location` | Required: `IN-UP` or `other` |

Unknown fields are rejected. Do not send coordinates, addresses, browsing area, pregnancy answers or other person facts. Requests use a JSON body; responses have `Cache-Control: no-store`.

The response echoes request ID, language and location, plus `status` and `items`:

| Status | Current result |
| --- | --- |
| `available` | For `IN-UP`, one `jsy-up-public-v1` listing with the current rule digest, supporting source metadata and localized limits |
| `no_coverage` | For `other`, an empty list; this describes app coverage only |
| `unavailable` | For `IN-UP`, an empty list when the parent admission or requested translation is invalid, missing or expired |

The client validates the response shape, request/language/location binding, known scheme ID, rule digest, source links and nonempty limits before rendering. The current client deliberately accepts only the one implemented scheme. The generated OpenAPI and TypeScript types are checked with the implementation.

## Admission, privacy and failure behavior

Discovery and screening share `load_localized_scheme`. It validates the parent packet, computes its original rule version, and applies the reviewed Kannada overlay when requested. Screening checks admission again; an earlier catalogue result cannot keep withdrawn content active. The [consumer review addendum](evaluation/KANNADA_CONTENT_REVIEW.md) binds the refactor without changing the scheme predicate, source claims, dates or content translations. The existing 3 November 2026 maintenance deadline remains in force.

Discovery has its own temporary session; launching screening clears it and starts a separate owned session. The server does not retain the chosen place or copy it into later requests. The client keeps the explicit place in component memory only. No browser storage, external provider, location lookup or application submission is involved. A deletion request can fail offline; the existing server expiry still applies.

Each lookup has a 20-second deadline. Offline state withdraws a displayed listing and disables retry until connectivity returns. Connection errors, rate limits and expired sessions use the existing localized recovery copy. Cancellation, reset, close, language change and unmount invalidate pending callbacks as well as aborting the request. A location chosen while offline requires an explicit retry.

## Verification and scope

Full local verification passed on 15 October and was repeated on 19 October: 528 backend tests, 172 frontend tests, source/review/admission validators, OpenAPI parity, generated types, TypeScript and production build. The new cases cover admission withdrawal/expiry, missing Kannada content, ownership, no-store, rate limits, malformed inputs/responses, request binding, all three language journeys, fresh-person resets, offline/retry and late responses.

The packaged-server smoke test passed on 15 October and again on 19 October, including discovery in all three languages and empty coverage for `other`. Real localhost browser checks used synthetic choices: 360px English flow through screening, browsing-area separation, place/person reset, unsupported-place messaging, and 320px Kannada/Hinglish layouts. On 19 October the remaining 320px Kannada check passed with scheme text and controls enlarged to 32px: buttons wrapped, document/control widths did not overflow, and keyboard focus was visible. These are desktop browser checks at phone widths, not actual phone or audience measurements.

No new state rule, benefit amount, personal-data collection, clinical answer, live speech or team dataset is added. Wider coverage needs a sourced packet, its actual review/admission and language support, plus explicit API/client catalogue changes and cross-location tests. A static listing is not an official benefit decision.

## Maintenance and rollback

Run `scripts/verify.py`, the packaged-server smoke test and the supported language journeys after catalogue changes. Preserve the source window; refreshing a source requires its separate evidence review. To withdraw this feature, revert the phase commit with its API contracts, UI copy and exact review bindings together, checking later dependencies first. The earlier scheme-screening API remains documented in [SCHEME_SCREENING.md](SCHEME_SCREENING.md).
