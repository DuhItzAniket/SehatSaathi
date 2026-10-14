# Optional language memory — phase 126

14 October 2026. Engineering and AI wording review by Codex. This feature implements the user's language roadmap without needing human training examples, a speech provider or location data.

## User behavior

- Start in English unless this browser has a valid saved choice from an earlier explicit Remember action.
- Remember this language saves the currently selected language. Choosing a different language alone does not overwrite the preference. The saved label shows which language will be used on the next visit. Press Remember again to replace it.
- Forget saved language removes the preference. The active language, current draft, conversation and scheme flow remain as they are for this visit. The next visit starts in English.
- Clearing the conversation or privacy expiry preserves the saved language. The privacy panel explains the separate forget control.
- Changing a preference in another tab updates the saved-choice label only. It cannot change the active language, reset a scheme flow, or cause a stale tab to write a preference back.
- Missing storage starts in English. Invalid/disabled locale codes are ignored and never displayed. Errors keep the assistant usable and show a localized explanation with retry/deletion controls. Failed deletion is never reported as successful.

## Exact storage scope

| Item | Allowed value |
| --- | --- |
| Origin | The app's own browser origin; no cross-origin transfer |
| Key | `sehatsaathi.language.v1` |
| Value | One enabled locale string: currently `en`, `hi-en` or `kn` |
| Write trigger | Explicit Remember button press |
| Removal | Only that key, on explicit Forget; never a whole-storage clear |
| Read | Startup, storage-change notification and readback after save/remove |
| Lifetime | Until Forget or browser/site-data deletion; browsers may evict it earlier |
| Transfer | No preference upload, account synchronization, cookie or analytics event |

The store accepts only a `Language`, validates it again at runtime, and never accepts a conversation object. It does not store raw questions, drafts, answers, recordings, session identifiers, ownership tokens, region, location, scheme facts, timestamps or a device identifier. A private browser window or another origin/browser may have different persistence behavior. The app does not promise storage durability or secure forensic erasure.

The storage getter and all operations are guarded. A readback must match before success is shown. A failed readback after a write/remove is reported as failure because the final state cannot be verified. Unknown or retired keys are not migrated or erased. Future schema/locale changes need a review of compatibility; an unavailable saved locale falls back to English without rewriting the stored value automatically.

## Review boundary

`scripts/check_source_boundaries.py` permits persistence only in the exact LF-normalized SHA-256 version of `frontend/src/languagePreference.ts`. All other production client files keep the existing persistence prohibition. Mutating the key, accepted value, validation or deletion scope invalidates this exception. The checker is a small source-pattern check, not a complete security proof or a substitute for reviewing future changes. Tests may seed synthetic browser storage to exercise failures.

The React hook uses lazy read initialization and explicit event-handler writes. Its single storage-event listener is cleaned up on unmount. Rendering, selecting a region/language, typing, replying, and clearing a conversation never write the preference. Status messages announce the result; the save control remains focusable and forgetting returns focus to it.

All ten added UI strings were compared in English, Hinglish and Kannada. [Kannada review addendum](../evaluation/KANNADA_LANGUAGE_REVIEW.md) records meanings and limitations; pack, draft and admission bindings were updated together. Health and scheme answer wording, numerical values and speech capabilities are unchanged. Native-reader and real-phone comprehension remain unmeasured.

## Verification and rollback

The phase record lists the checks actually run. Unit tests exercise denied getters, failed reads/writes/removals, quota failure, silent write/remove failure, invalid/disabled/prototype-like values and removal of only the owned key. App tests cover all enabled languages, explicit consent, reload without personal context, clear/forget differences, keyboard focus and cross-tab notification without writeback. Source mutation tests prevent broadening the reviewed persistence exception silently.

Actual local results: `scripts/verify.py` passed 493 backend and 103 frontend tests, all resource/admission validators, OpenAPI/generated types, TypeScript and the production build. The first focused run exposed Node 25's native storage colliding with the emulator; test setup now binds the [documented Vitest JSDOM instance](https://vitest.dev/config/environment) so synthetic data stays in the emulator's memory. The corrected focused run and complete suite passed. The existing Starlette/httpx deprecation warning remains unrelated to this phase.

Actual in-app browser checks used the local API and Vite preview: Kannada save via Enter, reload with language retained and draft/region cleared, forget via Space with current draft preserved and focus returned, next reload in English, Hinglish save followed by an unsaved switch to English and reload back to Hinglish, and the English privacy explanation. The 320px Kannada layout had no horizontal overflow and both preference controls measured at least 48px high. A 360px screenshot was inspected and saved locally under `work/phase-126-language-memory.png`. Test preferences were removed afterward and the temporary viewport override reset. Browser-policy failures and cross-tab behavior were simulated in tests; no physical phone or native-reader study is claimed.

Reverting phase 126 removes the preference UI and storage reader. A saved locale may remain in existing browsers; it contains only the language code and is ignored by the earlier app. Use Forget before rollback or the browser's site-data controls to remove it. Any future migration must preserve explicit consent and the absence of conversation storage.
