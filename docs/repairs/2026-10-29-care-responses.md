# Follow-up: turn recognized words into useful demo responses

29 October 2026. The user reported that voice capture worked but hospital/medical questions did not produce useful output. This is a bounded demo follow-up to the voice repair, not completion of Hindi phase 130 or unrestricted medical chat.

## Changes

- “Hospitals near me” now produces a reply and Google Maps search action. An optional typed town/village goes into an encoded, fixed-origin URL. No automatic GPS lookup, conversation export, provider account or invented hospital listing is involved. The user opens the external service explicitly and is told to verify location/services.
- Medical questions now get care-finding and health-reference options. An explicit adult fever/cough topic request returns one of two short source-linked summaries in English/Hinglish. Symptom descriptions, prescription questions, child context and modified/negated topic phrases do not automatically select those summaries. Kannada receives navigation and declared language limits. No medical intent accuracy or triage capability is claimed.
- The separate answer packet has a content digest, dated AI review, exact language coverage and an expiry. Changed/missing/expired evidence disables the addition. Original clinical/scheme packets and admission decisions are preserved. Review details and UK-versus-India limitations are in [DEMO_CARE_REVIEW.md](../evaluation/DEMO_CARE_REVIEW.md).
- English playback includes limitations. Transcript review receives focus and its button says **Send and get answer**. New replies scroll into view. Explicit topic/voice submissions preserve an unrelated typed draft; clearing removes all conversation-owned place fields.
- The container includes the new bounded packet; its HTTP smoke checks the new paths when current. Default cloud generation and transcription settings are unchanged.

## Verification

`scripts/verify.py` passed 557 backend tests and 178 frontend tests, all contract/type checks, existing source/privacy and admission checks, and a production build. Synthetic tests cover session ownership, transcript confirmation, exact adult-topic requests, child/modified-request exclusion, unsupported-language fallback, packet expiry/drift, fixed-origin URL encoding, clear/reset and typed-draft preservation. The retained non-failing Starlette/httpx deprecation warning remains.

The actual optional local speech smoke passed on the packaged server: synthetic English transcription, silence rejection, explicit confirmation and rejection after session clear. A headless Edge rehearsal used generated speech through a fake microphone: record → editable transcript → **Send and get answer** → hospital reply/search action. The fake device looped the phrase; no human speech-accuracy claim follows from this test. The typed medical → adult fever → source details journey also passed. A synthetic town changed only the Maps query; a separate unsent draft survived the topic action. At 360 px, document width was 360 px with no horizontal overflow; the full-page screenshot was visually inspected. Clear removed all articles, place inputs and the draft, with both browser storage areas empty. Browser artifacts stay in ignored `work/output/playwright/`.

The packaged default-mode HTTP smoke passed separately on port 8788, including hospital, medical and adult-fever routes. That temporary server was stopped; the English voice demo stays on 8787. No participant audio or personal narratives were used in these tests. React review checked unique labels, memory-only place state, fixed external origins, busy action controls, focus and message scrolling.

## Limits and rollback

This is a local demo using authored responses, not a live generative medical assistant. Maps results, hospital availability, clinical safety and native comprehension have not been evaluated. Source links require internet. The six exact adult-topic phrases are a transparent routing baseline, not trained medical NLU. General medical questions outside the two topics receive navigation rather than invented advice. Phase 130 and the wider dataset/language/release work remain pending.

The Git commit containing this record is the change inventory. Revert that commit, rebuild and restart the local server to roll back. Keep the earlier voice-state repair. The participant-data folder and its originals are untouched.
