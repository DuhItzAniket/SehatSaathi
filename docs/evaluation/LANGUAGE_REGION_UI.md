# Language and region interface checks

## Phase 124 — 13 October 2026

English and Hinglish buttons now sit below the sphere. A native select labelled All languages offers the complete enabled list. The phase 123 suggestion policy supplies display order; unavailable candidates cannot appear. There are two usable languages, so the interface shows two buttons. Hindi and Hinglish remain separate catalogue identities.

One App language state drives the buttons, select, copy and API locale. Switching stops media and clears a stale notice while preserving the typed draft. Existing scheme-language reset and its disclosure remain in place. Switching is disabled during a pending chat turn; pressing the already selected language leaves media alone. No storage, browser-language startup change or location request was added.

### Verification performed

- Full local verification: 369 backend tests, 71 frontend tests, source/draft validators, API contracts, TypeScript and production build passed.
- Five new tests cover enabled-only suggestions, native labels, selected state, keyboard/menu actions, pending-turn disabling, typed-draft locale submission and media cancellation behavior.
- Real local API journey in the in-app browser at 360 × 800: type an app-help question in English, switch to Hinglish, retain the draft, send and receive the updated Hinglish navigation answer; switch back with the native select.
- Keyboard Tab/Space selects Hinglish. All three language controls are at least 48px high at normal size. The measured page width is 345px within a 360px viewport, including its scrollbar.
- An ignored local QA page loaded the actual App with only the new controls' text doubled (buttons/select 32px, menu label 28px). English and Hinglish labels and the menu remain readable without horizontal overflow. This is a control text-enlargement check, not a claim of browser zoom or real-device accessibility testing. Local screenshot: `work/phase-124-enlarged.png` (not committed).
- React review: derived suggestions, one language state, native buttons/select, no new effects, dependencies, requests or persisted state.

### Remaining limits

No native-user comprehension study or new-language browser journey is claimed. Kannada is still an inactive AI draft. Its new label and corrected help answer retain draft status and exact version bindings. Manual region selection follows in phase 125; geography never decides what language a person speaks.

## Phase 125 — 13 October 2026

The optional area panel starts closed. It offers the existing authored Karnataka and Bengaluru profiles plus a general fallback for unlisted areas. Native radio choices can wrap long labels. Skip clears the area, closes the panel and restores focus to its summary. The summary shows the current choice and can reopen for changes.

The App owns a separate `RegionId | null` state. Only `LanguagePicker` receives it for suggestion ordering; no conversation API, scheme facts or language-setting callback receives it. No storage or location API is used. Conversation clear, the existing privacy-expiry callback and page departure clear the state; a fresh page starts without an area. English/Hinglish currently fill both authored profiles, so choosing an area does not create five usable languages.

### Verification performed

- Full verification: 369 backend and 76 frontend tests, source/draft validators, OpenAPI, TypeScript and production build passed.
- Five new tests cover skip/focus, keyboard radio selection and general fallback; typed draft and explicit scheme-fact preservation; chosen language, no storage/location access and fresh mount; offline selection and clear/page-departure reset. The scheme integration fixture progresses through synthetic facts, allowing an assertion that an explicit `IN-UP` answer survives browsing-area changes.
- Real local API journey at 360 × 800: choose Bengaluru with an unsent English draft; open JSY; explicitly choose Uttar Pradesh delivery; change browsing area to Karnataka; continue to the facility question. The English locale and draft remain intact. Skip preserves the scheme question and restores summary focus.
- Hinglish panel: open with Enter, choose Karnataka with the radio keyboard arrow, inspect selected state and labels. The summary, label targets and skip button are each at least 48px high; the page has no horizontal overflow. Reload resets area and the existing non-persisted language state.
- Doubled text in the ignored actual-App QA page: 28px region summary/help/skip and 32px radio labels wrap at 360px without horizontal overflow. The long Hinglish fallback and Bengaluru labels remain readable. Local screenshots: `work/phase-125-enlarged.png` and the sibling output `SehatSaathi_Phases_124_125.png`. Browser viewport override was reset after verification.
- React review: one separate region state, a typed profile ID, derived labels, native disclosure/radios, imperative focus only for Skip, no effect synchronization, new dependencies or requests.
- Phase 124 GitHub CI completed successfully (`38374181409`).

### Remaining limits

Only the two authored regions have profiles; all other places use general enabled-language suggestions. These profiles are product choices, not measured speaker rankings. No GPS, nationwide scheme catalogue, persisted preferences, native-user study or new speech capability is claimed. The nine new Kannada UI labels remain inactive AI drafts with updated baseline bindings. Team-collected examples and recordings remain untouched.
