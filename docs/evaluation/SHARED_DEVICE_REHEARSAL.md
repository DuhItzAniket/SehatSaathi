# Shared-device browser rehearsal

Phase 095 · 29 October 2026 · Synthetic laptop engineering evidence.

Execute `playwright-cli -s=privacy run-code --filename ../scripts/browser/privacy.js` from `work/` in a fresh isolated Edge session open to the built loopback app. Close that test session afterwards because it installs a virtual browser clock. It never prints session tokens or sends anything outside loopback.

Observed passing outcomes:

| Case | Result |
| --- | --- |
| Answer + optional place + unsent draft, then Clear | All conversation-owned fields removed; server DELETE acknowledged with 204 |
| Reuse the cleared session | Real API rejected the request |
| Explicit Remember | Only the locale value `en` persisted; session storage empty |
| Reload after an answer | No previous conversation or draft restored |
| Navigate away, then browser Back | No previous conversation or draft restored |
| Thirty-minute inactivity | Advancing the browser clock 1,801,000 ms cleared visible answers and draft; selected language remained |

The virtual clock is installed before creating app timers. This verifies the actual rendered expiry path without claiming a 30-minute wall-clock or real-phone study. Server TTL boundaries already have deterministic `SessionStore` tests; the browser clock does not advance server time. In this online test the Clear path invalidates server state; offline deletion still relies on the documented server TTL.

The inputs are deliberately synthetic. No participant recordings, names, transcripts or consent documents were involved. This is application-level behavior, not a forensic browser/OS privacy audit. Unavailable browser storage, network recovery and stale callbacks retain their separate regression coverage. No production code needed changing in this checkpoint.
