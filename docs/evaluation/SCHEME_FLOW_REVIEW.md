# Phase 062: guided scheme questions

AI interface and engineering review by Codex, 10 October 2026. This is not a target-user study, native-reader sign-off or official benefit decision.

## Implemented journey

The assistant offers **Check JSY childbirth support** when its capability is available. Scheme-related chat replies also offer that action. A typed `JSY` request now reaches the scheme-navigation reply; no facts are extracted from its wording. The check opens inline and asks only the first missing field returned by the phase 061 API: delivery state, pregnancy/delivery context, then facility type when relevant.

Each explicit choice goes to the same reviewed predicate. A known unsupported value ends the questions without asking for further personal facts. **Not sure** stops the check as incomplete and submits no guessed value. The result retains the server's source, limits and lack of official approval. Missing, expired or withdrawn admission cannot produce a match through this UI.

The frontend checks response identity, language, rule version, supported statuses and missing-field names before rendering. It rejects missing source/limit metadata for admitted results. A versioned response is evidence of a specific package, not proof of current local eligibility.

## Privacy and asynchronous behavior

- The guided check has a separate owned temporary session. Its facts live only in component memory and are sent only to the local application API. The server evaluates each request independently.
- **Start again / another person** aborts pending work, clears the check and obtains a fresh session. Closing, global clear, privacy expiry and unmount remove the session and discard facts. The normal conversation is never used as a source of screening attributes.
- Changing language starts a fresh check. This tradeoff is stated before the questions; it prevents old-language responses or prior facts reappearing after a switch. Ordinary typed chat drafts remain separate.
- A request generation counter ignores stale replies even when a transport does not honor cancellation. Requests have a 20-second timeout. Network retry preserves explicit choices; offline retry waits for connectivity. An expired session requires starting again.
- Guided answers currently use buttons. Typed/spoken responses do not populate these fields, as the interface states. No additional microphone or provider access was introduced.

## English and Hinglish copy review

The new `scheme*` interface strings (excluding the existing `schemes` label) were reviewed together. The title, scope, questions, choice labels, uncertainty, retry and reset messages preserve the same behavior in both languages. Government PHC/CHC/FRU labels spell out facility names; hospital choices preserve the general-ward restriction. Unknown facility type remains a valid reason to stop. No rural comprehension or pronunciation result is inferred from AI review.

The matching content digest for each selected copy set is recorded in [scheme-flow-copy-062.json](scheme-flow-copy-062.json). These hashes identify this interface review only; the phase 061 predicate and response-copy review are unchanged. Earlier whole-pack review hashes remain historical records of their own versions.

## Verification performed

Automated checks passed 245 backend and 44 frontend tests. Added coverage verifies one-question sequencing, exact submitted facts, early exit, unknown answers, person/language reset, late replies, retry, offline behavior, session cleanup, global clear, capability-dependent entry and malformed responses. Initial test failures were in test selectors: native source details also expose a group role, and Testing Library does not accept Playwright's `exact` option. The selectors were corrected; the complete frontend checks then passed.

Real local API browser checks used a 360 × 800 viewport and synthetic choices only:

1. English: Uttar Pradesh → yes → government PHC → bounded possible-match result with source limits.
2. New person → another state → immediate outside-scope result without asking about pregnancy.
3. Switch to Hinglish → fresh state question → not sure → incomplete result without a rejection claim.
4. Fresh Hinglish check → Uttar Pradesh → yes → government PHC → Hinglish result and source limits.
5. Close → typing field receives focus. Type `JSY` → scheme reply offers the check. Global clear removes it.
6. At the facility question, the page width was 345 pixels inside the 360-pixel viewport, with no horizontal overflow. Choice buttons were at least 49 pixels high. Focus moved to each question/result heading. The viewport override was reset afterward.

[Phone screenshot](../qa/062-guided-scheme-phone.png). Browser testing establishes behavior on this desktop browser at phone dimensions; it does not establish actual rural-device usability.

## React review and remaining limits

Applied the React review skill to `App`, `SchemeCheck` and the evidence component. The flow uses explicit event handlers, a component-owned API instance, cleanup of pending requests, derived question state, stable option keys, semantic question groups, visible focus and ordinary HTML buttons. Existing source rendering is reused through a narrow type. No new dependencies, browser persistence or hidden provider requests were added.

Coverage remains the phase 061 published Uttar Pradesh government-facility branch. This phase adds no amounts, document requirements, application channel or clinical assessment. Facility labels may still be unfamiliar; the not-sure path avoids forcing a guess. Phase 063 must verify any document checklist before showing it.
