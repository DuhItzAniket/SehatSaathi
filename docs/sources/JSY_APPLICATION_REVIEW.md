# JSY registration-help review — phase 064

AI source and English/Hinglish wording review by Codex, 12 October 2026. No independent, official, clinical or native-reader approval is claimed.

## Supported scope

Two starting actions appear after a matching Uttar Pradesh government-facility check: ask an ASHA about pregnancy-care registration and JSY; ask the ASHA to help identify a government health centre for delivery, where the current process can be confirmed. This is local registration navigation. It does not claim a complete application workflow, online portal, form submission, benefit approval, payment date or available appointment.

Each step points to PDF page 2, section 3.1 of the [saved national JSY guideline](https://nhm.gov.in/WriteReadData/l892s/97827133331523438951.pdf), source `nhm-jsy-guideline-legacy`, retrieved 4 October 2026. Its SHA-256 remains `9d6722ef79848695ebde7f7f77cc483eb7335395e39e211477e23ed058fa6953`. The extracted section was compared with a fresh Poppler rendering. The relevant words were legible despite existing Symbol/ArialUnicode font warnings. The first bullet assigns registration support to ASHA; the fourth describes identifying a functioning government health centre or accredited private facility. This app retains only the government-facility scope. Asking staff to confirm the current process is a navigation instruction, not a claim that the legacy passage describes today's procedure.

The live NHM landing-page retrieval failed on 12 October. Official-source search still exposed ASHA's linking role. Search also found older ASHA manuals and Maharashtra-specific registration information; neither was used to establish a current Uttar Pradesh process. No user-facing contact number, address or online application URL was inferred. Saved retrieval dates and the 3 November recheck deadline are preserved; the updated packet's AI review date is 12 October.

The NHM permission ledger now covers the selected government-authored registration and facility-navigation roles on page 2 as well as phase 063's card names. No clinical schedules, medications, transport entitlements, payment methods, deadlines, private-facility rules, source artwork or signatures are reused.

## Meaning and interface review

English and Roman Hinglish preserve the same worker, actions, government-facility scope, old-source date and uncertainty. “Aavedan jama nahi karta” explicitly says the app submits no application. “Pakka karein” asks for local confirmation rather than asserting success. The ASHA term is explained as the village health worker. A collapsed native disclosure keeps the main result short; each ordered step has its own source disclosure. No form, submission action, personal-data input or new request is added by opening it.

The response's `application_guidance` is null for incomplete, unsupported and unavailable results. Only `local_registration_help` / `asha_in_person` is accepted. The exact packet digest, individual step review decisions, source IDs, sections and both language copies are checked at admission. Missing/altered/expired evidence withdraws the combined scheme feature. Existing screening facts and predicate are unchanged.

React review: stable step IDs, semantic ordered list, native keyboard disclosures, visible focus, safe source links, no new effects/state/dependencies. The existing guided component owns reset, language remount, abort and stale-response protection. Moved the existing `useId` import to the top of the document component for readability.

## Verification

- Full local verification: **277 backend tests, 50 frontend tests**, source/admission validators, 28 emergency cases, contract/type checks and production build.
- Expanded packaged-server smoke test passed on localhost:8787; the temporary process was stopped afterward.
- Real local API at 360×800: English and Hinglish matching paths, opening guidance, step text, English source details, language reset and global clear. Both page widths were 345 within the 360-pixel viewport; the English outer disclosure measured 71 pixels. No form or input existed inside the guidance.
- The long-running Vite server initially served a stale SchemeCheck module even after page reload. Restarting the known preview process resolved it; final checks used current code. [Saved phone screenshot](../qa/064-registration-help-phone.png) was visually inspected.

These checks demonstrate engineering behavior with synthetic choices. No real participant or phone study occurred. Complete current local application steps remain unverified. Revert the full phase commit, including packet/review, API types and client, to roll back.
