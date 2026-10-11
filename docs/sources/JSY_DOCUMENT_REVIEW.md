# JSY document notes — phase 063

AI source and English/Hinglish wording review by Codex, 11 October 2026. No human, native-reader, clinical or official approval is claimed.

## Decision and scope

Admit two **partial source notes**: JSY card and MCH card, as named in the saved national guideline. The heading is “Documents to ask about”, not a complete list of current Uttar Pradesh requirements. The notes appear only after the existing government-facility predicate matches. They do not add document possession to eligibility facts or assert that either card is a prerequisite for care, registration or payment.

The phase acceptance is unchanged: every item and allowed alternative has source evidence. Both displayed items have individual references. **No alternative is admitted.** The data model permits future reviewed alternatives within an item; each must have its own ID, evidence and review decision. Synthetic alternatives exist only in tests. A complete current state-specific checklist remains unresolved, as recorded in phase 048.

## Source inspection

Used the [national JSY guideline](https://nhm.gov.in/WriteReadData/l892s/97827133331523438951.pdf), acquisition ID `nhm-jsy-guideline-legacy`, saved 4 October 2026. The local PDF was rehashed against `9d6722ef79848695ebde7f7f77cc483eb7335395e39e211477e23ed058fa6953`. Read the extracted page and inspected the rendered PDF page 3. Section 4.2 names a JSY card along with an MCH card for registered beneficiaries. This passage supports the two card names, not a complete current document checklist. The rendering emitted Symbol/ArialUnicode font warnings; the relevant section was legible and matched the extraction.

On 11 October, web retrieval of this PDF and the NHM JSY landing page timed out. Their saved retrieval dates were retained. A bounded official-source search found state-specific material for Goa and Maharashtra, a Chandigarh service description and a Uttar Pradesh evaluation report; these do not establish this branch's current checklist. Search results containing JSY references inside other schemes' forms were not used. No search snippet was admitted as a requirement.

The existing hash-bound NHM copyright policy and selected government-text permission apply. The permission ledger now limits shipped legacy-source material to these card names and their dated source context. No source images, logos, forms, signatures, clinical instructions or large passages are redistributed. The raw PDF and local render remain ignored.

## Item decisions and exclusions

| Item | Evidence | Decision |
| --- | --- | --- |
| JSY card | PDF page 3, section 4.2 | Supported as a card named in the saved guideline. Ask the health worker about its current local use. |
| MCH card | Same section | Preserve the source name. Do not silently substitute “MCP card”, an antenatal record or another document. |
| Replacements | Not established for this branch | No accepted replacement is listed. “Not verified” does not mean alternatives are prohibited. |
| BPL/SC/ST certificates and referral slip | Nearby private/HPS provisions have different scope and known conflicts | Do not import into the Uttar Pradesh government-facility notes. |
| Aadhaar, bank/passbook, birth certificate, copies, originals, attestation | Not established by the inspected passage | No requirement or exemption asserted. |

The UI directs people who lack or do not recognize a card to their health worker. It makes no benefit rejection and offers no document upload or identity-number field. All three screening facts and their source bindings remain unchanged.

## Wording review

Both languages preserve: older saved source; incomplete list; no confirmed current state checklist; unverified alternatives; ask the ASHA/government health centre; no decision based on missing documents. Roman Hinglish “adhoori list” means partial list and “pushti nahi” means not confirmed. Card names remain identical to the source so that an unverified synonym is not presented as an accepted substitute. No target-user comprehension result is claimed.

The data packet and both language copies are bound by the scheme review digest. Review date becomes 11 October; the existing **3 November 2026** refresh deadline is preserved. These are maintenance dates, not policy effective dates. The existing fail-closed admission withdraws the entire dependent scheme feature if either the rule or document packet is changed, incomplete or stale. The clinical knowledge manifest remains empty.

## Engineering review and verification

The API supplies `document_checklist` only for `potential_match`; every other result uses null. Each choice carries its own attributed source and page/section. Legacy document evidence is kept out of the rule's top-level evidence list. The browser validates limits, unique identifiers, choice evidence, source URL and matching-result scope before rendering. Rendering uses plain text and existing safe links.

React review: the small component adds no requests, effect or persistent state; stable item IDs and `useId` support semantic lists and uniquely labelled regions. Native source disclosures are keyboard accessible with visible focus and 48-pixel targets. No dependency was added. Reset, language change and late-response suppression remain owned by the existing guided flow.

Initial verification caught a test date changed to the approval date instead of the preceding day, a fixture missing the new response field and missing test cleanup. These were corrected. The new component also uses a unique heading ID so multiple instances cannot share an accessible name by accident. Final executed counts and browser observations are recorded in [phase 063](../phases/063.md).

Final local verification passed **262 backend tests and 47 frontend tests**, the source/admission checks, 28 annotated emergency cases, API contract/type checks and production build. The expanded packaged-server smoke test passed with `SEHAT_SERVE_FRONTEND=1` on localhost:8787. An initial attempt at the API-only development server returned the expected missing-root 404; the packaged configuration corrected the test target. The temporary packaged server was stopped afterward.

Browser QA used the real local API and synthetic choices at 360×800: English and Hinglish matches showed both cards, dated limits and individual source details; restarting removed the checklist; another-state input had no checklist; changing language reset the facts; global clear removed the Hinglish result. Both languages had page width 345 within a 360-pixel viewport. Source disclosure targets measured 48 pixels. There were no document input fields. [Phone screenshot](../qa/063-document-checklist-phone.png) was saved and visually inspected. This is desktop browser emulation, not a real rural-user or device study.

## Maintenance

Obtain and compare applicable official current state guidance before presenting a complete checklist or adding alternatives. Review each item and both language labels; record exact source hashes and permission scope; then update the digest and run admission, contract, backend, frontend and browser checks. The packet is versioned by digest even though its stable scheme ID is unchanged. Revert the complete phase commit to restore the previous API, client, packet and review together.
