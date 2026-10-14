# Kannada text preview and cross-language regression

14 October 2026 · Phase 117 · AI-reviewed development preview.

## Enabled scope

Kannada now appears in the quick choices and all-languages menu. Its reviewed UI and local preview answers support typing, app help, official scheme navigation, explicit emergency-contact requests and the existing guided JSY branch. The five whole-message help aliases come from the phase 114 review. Broader Kannada intent understanding has not been trained or measured; unmatched questions receive the Kannada limited-coverage response.

The Kannada JSY overlay uses the phase 115 reviewed strings and the **same parent rule version** as English and Hinglish. It preserves Uttar Pradesh, the listed government facilities, district/state general wards, missing-information semantics, partial document notes and ASHA registration guidance. Selecting Kannada or the Bengaluru browsing area does not infer a scheme fact. Parent expiry still disables all scheme results; changed translation evidence disables the Kannada result with a Kannada unavailable message and no benefit advice.

Health cards, automated symptom assessment, Kannada ASR/TTS and cloud generation remain disabled. Microphone practice is labelled as local recording only. No native speaker, clinician or government approval is claimed. Human collection files and dataset splits were not changed.

## Admission and maintenance

[The separate text admission](../../data/locales/admissions/kn.json) binds the runtime pack, alias list, scheme translation and their earlier review records. The runtime UI copy is exactly the reviewed draft; runtime scheme strings equal the reviewed inactive snapshot. Earlier phase 113–115 files remain as historical draft/review evidence. Their validators now allow a separately admitted copy without changing the old review's false activation/approval flags.

The backend validates this explicit admission at startup. The scheme overlay checks it again for each Kannada screening request and requires the exact parent packet and review. A copy or registry entry alone cannot authorize the preview. To change wording, perform an honest meaning comparison, update the affected review and admission hashes, then run the full checks. Do not merely recompute hashes to conceal changed meaning. An invalid configured locale causes startup validation to fail; restore or deliberately withdraw the affected locale consistently from the contract, frontend and registry.

The source admission deadlines stay unchanged: JSY **3 November 2026**; emergency-contact navigation **8 January 2027**. The health draft maintenance date is still **8 November 2026**. Translation or UI integration does not refresh the underlying source.

## Emergency-contact AI comparison

The [MHA ERSS page](https://www.mha.gov.in/en/commoncontent/emergency-response-support-system-erss) was read on 14 October and confirms 112 as India's unified emergency number. The visible source record retains its previous 10 October checked date. The existing English/Hinglish text and aliases are unchanged, and the navigation review's original expiry is retained.

The Kannada answer and dialog were compared with the English text: they keep the India qualification and 112, say the app cannot assess an emergency or call on the user's behalf, and direct the user to the manual contact option. The answer keeps the outside-India limitation. The phone link is `tel:112`; testing inspected the link without placing a call.

| Exact Kannada alias | AI back-translation |
| --- | --- |
| ತುರ್ತು ಸಹಾಯ ಬೇಕು | I need emergency help |
| ತುರ್ತು ಸಹಾಯ ಸಂಖ್ಯೆ ಯಾವುದು | What is the emergency-help number? |
| ಆಂಬುಲೆನ್ಸ್ ಬೇಕು | I need an ambulance |
| 112ಕ್ಕೆ ಕರೆ ಮಾಡಿ | Call 112 |

These are explicit contact requests, not symptom classifiers. Matching uses the existing whole-message normalization. Quoted, negated, historical and extended requests do not match these aliases. This narrow review does not establish Kannada clinical interpretation or native comprehension.

## Verification actually performed

- Full `scripts/verify.py`: **483 backend tests and 78 frontend tests**, OpenAPI and generated type checks, TypeScript and production build passed.
- The built frontend and API passed `scripts/smoke_server.py` on a localhost packaged server, including Kannada text, scheme status/rule-version parity, disabled Kannada speech, static assets, source protections and session removal.
- Thirty-two new backend tests compare the same facts across all three languages, including six admitted facility types, unsupported facilities/state/pregnancy, and incomplete facts. They compare statuses, missing fields, canonical rule versions, document identities and evidence. They also exercise damaged/missing admission, altered parent rules, explicit contact aliases, negative cases, speech-disabled behavior and authenticated HTTP ownership/reset.
- Two new frontend tests cover Kannada typing with a preserved draft, speech-unavailable handling, switching an existing scheme to a new empty Kannada check, region separation, uncertainty and restart. Existing language-menu and suggestion tests now cover the three enabled packs while keeping planned languages unavailable.
- Real local API and browser at `127.0.0.1:5173`: Kannada sample help answer; complete synthetic JSY government-PHC match; document and registration details; language switch resetting the scheme; not-sure exit; microphone dialog to typing focus; emergency source/phone link; clear behavior; Bengaluru suggestion order; keyboard Space/Enter language selection.
- Phone viewports **320×760 and 360×800**: visible Kannada glyphs, no horizontal document overflow, and language controls at least 48 CSS pixels high. The Kannada choice sits in the middle for the authored Bengaluru suggestion profile. This is not a measured regional speaker ranking.

These are desktop browser viewport checks, not real-phone speech, native-user comprehension or screen-reader testing. A temporary verification server on port 5174 was rejected by the app's existing origin boundary; the successful flow used the configured 5173 address. No origin protection was weakened. The unrelated IPv6 service on that port was left untouched; this preview binds explicitly to `127.0.0.1`.

## Dependency exception and next step

Phase 117 text work was brought forward under the user's instruction to continue independent work while data is collected. Phase 116 remains pending actual Kannada ASR/TTS and phone evidence. Completing this text checkpoint does not complete that dependency or establish voice support.

Next independent product work: phase 126, optional remembering of an explicit language choice with a forget control and no conversation persistence. Hindi, Tamil and Telugu continue through their own draft, review and integration phases as evidence becomes available.
