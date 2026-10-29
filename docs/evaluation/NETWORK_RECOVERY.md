# Network recovery rehearsal

Phase 094, 29 October 2026. Independent laptop engineering work while phase 093 actual-target-device accessibility remains pending.

Run the built loopback app in an isolated Edge/Chromium Playwright CLI session, then run `playwright-cli -s=release run-code --filename ../scripts/browser/recovery.js` from `work/`. The harness rejects non-loopback sites and uses synthetic questions only. Browser artifacts belong in ignored `work/output/playwright/`.

The actual browser rehearsal covers:

- Offline event and connection notice; typing retains the draft and Send is disabled.
- One injected connection reset during a turn; the question remains visible and the connection error is explained.
- A 1,200 ms delayed successful retry against the real API, retaining the original turn ID and displaying exactly one reply.
- A real API reply held until after Clear; the canceled response cannot restore the old conversation.

These are controlled browser faults against the packaged laptop server, not measured rural mobile-network conditions. The 20-second client turn timeout and unit regressions remain separate from this short delayed-response check. The UI does not offer offline medical answers or cache API content. A cold offline page load is not supported; start the local server before the presentation. No retry silently enables another provider.

No production code needed changing for these cases. The repeatable browser harness and measured evidence close this checkpoint; existing native-device and wider provider tests remain pending.
