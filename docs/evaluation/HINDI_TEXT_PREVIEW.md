# Hindi text preview — phase 130

29 October 2026. Reviewed by Codex (AI) under the user's requested self-review approach. No native-speaker, clinical, government or participant approval is claimed. Hindi (`hi`, Devanagari) and Hinglish (`hi-en`, Roman text) remain separate choices and saved preferences.

## Meaning review and admission

The 173 Hindi UI strings and eight help responses were compared with the retained English baseline. The unchanged draft is copied into the runtime registry only with exact admission bindings. The interface still has draft release status; a successful engineering check is not proof of rural comprehension.

| Scope | Meaning comparison and boundaries |
| --- | --- |
| Speak / type / edit / send | Recording, recognition and explicit confirmation stay distinct. Unavailable Hindi speech offers typing, practice or English. No automatic upload or playback. |
| Clear and remember | Clear removes conversation and person facts; Remember saves only a language; Forget is separate. Failed storage operations remain visible. |
| Area and scheme place | Browsing suggestions do not set the delivery state. GPS is optional and local to the browser. A place change resets scheme facts. |
| Scheme decisions | “Matches published criteria” retains facility confirmation, no payment guarantee and no approval. Missing facts and unsupported places never mean ineligible. Source dates, general-ward restrictions, JSY/PHC/CHC/FRU names and document identities are preserved. |
| Source-bound overlay | All 19 title/message/document/application strings are translated against the saved English packet. Old-guideline, incomplete-local-list, missing alternatives and no-submission limits remain explicit. Parent packet/review digests must still match; source expiry is unchanged. |
| Emergency contacts | Three whole-message aliases mean requests for a number/contact, not detection of illness. Negation, quotes and added context are excluded. The original current India-112 admission is still required. The translated answer retains India-only scope and inability to call/assess an emergency. |
| Care navigation | Hospital search is external Google Maps with an optional place. No location/bed/suitability assertion. Hindi medical requests get navigation and an English-source notice; adult fever/cough summaries remain English/Hinglish only. |

Vocabulary such as पात्रता, पंजीकरण, प्रथम रेफ़रल इकाई and जनरल वार्ड remains precise but needs audience testing. Labels and accompanying explanations provide context; no native comprehension result is invented. Existing general-help fallbacks remain limited; the current care-capability notice takes precedence on the home/coverage screen.

The new admission binds the runtime pack, retained draft, English baseline and complete Hindi resources. Altered resources fail closed. Parent source digests separately govern the scheme and care overlays. `backend/app/hindi_preview.py` contains no medical model, provider request, speech enablement or new policy predicate.

The Kannada consumer binding is deliberately refreshed for the reviewed `scheme_screening.py` diff: Hindi overlay selection and Hindi unavailable text are added; the Kannada selection, source checks, canonical facts, rule version and result semantics are unchanged. Its historical review date and source deadlines are not renewed. Cross-language tests check the retained behavior.

## Verification scope

Synthetic backend checks compare Hindi and English statuses, missing fields, rule versions, evidence, document identities and application references. They exercise actual owned API requests, review drift, parent drift, contact negation/quotes, clearing and disabled Hindi speech. Frontend checks include Hindi in memory, device-area, discovery and external-search tests. The phase record contains final test totals and real browser results.

This phase advances text support only. Tamil/Telugu drafts, wider languages, actual Hindi speech, participant studies, source refresh and other-state schemes remain separate work. Revert the phase commit and rebuild to remove the Hindi preview; retain earlier English voice and care-response fixes.
