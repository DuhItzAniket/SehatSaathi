# English interface review — phase 055

Reviewed 9 October 2026 by Codex (AI self-review). This is a development review, not a target-user study or native-human approval. The locale remains `ui_review: draft`.

## Scope and version

Read the full English locale and inspect its use in App, VoiceSphere and TranscriptReview. Check the main journey for literal actions, understandable next steps, recording consent, editing, sending and clearing. English locale SHA-256: `129ce0291799cba2850a43c3ccb0151fc29c28f179e4427d322bb0af45025e58`. Git records the component and test versions.

The original criterion was “Target users can identify speak, stop, edit and send”. The user's instruction to act as reviewer replaces that checkpoint with AI wording and behavior review. It cannot establish that rural users understand these controls. Actual studies remain pending in phases 097–099.

## Findings and changes

| Finding | Change and reason |
| --- | --- |
| “Sphere” describes the design rather than the control | Intro and help answer say “round microphone button”. |
| The opening question implies a health assessment | “How can I help you?” and the existing coverage notice describe the limited app. |
| “Speech recognition” and “transcribe” obscure the action | Explain turning a recording into words, testing the microphone, and typing instead. |
| Edit instruction could imply recording has not been transmitted | Tell users to fix the words and press Send; recording consent still precedes processing. |
| Stop and clear labels hide their effects | “Stop recording” and “Clear and start again” state the actions. The expired-session message uses the actual clear label. |
| Phone Send button hides its text | Keep Send visible alongside its icon at the narrow breakpoint. |
| Language names below the sphere could imply speech support | Replace them with a localized voice-options hint; capability-specific disclosure still decides available actions. |
| Choosing typing leaves focus on the opener | Focus the input after the native dialog closes. Other dialog close actions retain normal focus restoration. |

Recording practice remains separate from transcription. Local/cloud processing notices name where audio is processed. Microphone consent, failure, offline and session-expiry routes retain explicit alternatives. Existing medical and emergency statements were not expanded. Some privacy/source text still needs audience testing; no readability score is asserted.

## Verification actually performed

- Full local verification: 149 backend tests and 31 frontend tests; source/health validators, OpenAPI and generated types, TypeScript and production build passed.
- Browser with real local API at 360 × 800: sample help fills a draft without sending; Send returns the updated help answer; Clear removes it; voice dialog describes practice and typing.
- Reproduced the focus defect before repair. After repair, choosing typing closes the dialog and focuses `question`. Added a regression that models native opener-focus restoration, retains an existing draft and checks that no turn or transcription is sent.
- Phone document width 345 within viewport width 360; Send text visible. Desktop document width 1265 within viewport width 1280; Send text visible.
- Recording/edited-transcript paths are synthetic component tests, not actual microphone use in this review. No emergency call was placed.
- React checklist: transient focus intent uses a ref; focus follows modal closure; no new dependency, request, persistent storage or rendering-time side effect. Voice labels continue to come from locale packs.

![English phone layout](../qa/055-english-phone.png)

## Remaining work

No rural participant, screen-reader session, phone keyboard or comprehension study was run. No claim of voice accuracy or clinical readiness follows from this review. Next: phase 056 applies the same review to Hinglish. The current preview uses default speech-disabled configuration; the optional local English worker remains separately documented.
