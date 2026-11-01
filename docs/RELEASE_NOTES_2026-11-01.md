# Laptop demo release — 1 November 2026

This release completes the prepared laptop demonstration: English voice input leads to editable words and a supported response; English, Hinglish, Hindi and Kannada support typing. It is a development preview with a bounded answer catalogue, not a finished rural pilot or general medical chatbot.

Open **Start Demo.cmd**, then use **http://127.0.0.1:8787/**. Keep the launcher running. The [presenter script](DEMO_SCRIPT.md) gives a five-minute sequence and fallbacks; the [laptop runbook](LAPTOP_DEMO.md) explains startup, microphones and future hosting.

## Available in the demonstration

- A listening sphere driven by recording/playback state, editable transcript, explicit Send and optional installed English playback.
- Hospital-search navigation with optional place entry; general adult fever/cough information in English/Hinglish with sources and limits.
- The source-bound Uttar Pradesh JSY government-facility check, partial document notes and ASHA registration guidance. It reports potential matches, not benefit decisions.
- Hindi and Kannada text previews alongside English and Roman Hinglish. Optional area suggestions retain the selected language; scheme delivery location remains separate.
- Explicit locale memory, conversation clear, late-response cancellation and recoverable failed requests.
- A reproducible packaged web/API build and separate optional local Whisper installation. No AWS/Firebase account is needed to run this laptop build.

## Completed in this release session

| Phase | Change | Evidence |
| --- | --- | --- |
| 105 | Patched audited dependencies, verified lock/secret patterns and repaired the Hindi container smoke | [Audit](evaluation/RELEASE_AUDIT.md); commit d063752 |
| 106 | Reviewed actual advertised languages, content and speech; corrected stale documentation | [Coverage](evaluation/RELEASE_COVERAGE.md); commit 4f7abf2 |
| 086 | Measured local voice stages with all 20 synthetic samples retained | [Latency](evaluation/LOCAL_VOICE_LATENCY.md); commit fb49be1 |
| 087 | Checked real-process budget restart/retry/concurrency and fixed SQLite handle closure | [Budget rehearsal](evaluation/BUDGET_RESTART.md); commit ba62066 |
| 108 | Prepared and rehearsed the presentation and unavailable-service fallback | [Script](DEMO_SCRIPT.md); commit 02850a4 |
| 109 | Collected release scope, verification, limitations and next work | This file and the containing checkpoint commit |

The roadmap has **92 of 136 checkpoints complete** after phase 109. Nonsequential work is documented in each phase record. The remaining 44 checkpoints are not marked complete merely because this demo works.

## Verification: measured, simulated and pending

Full local verification on 1 November passed **571 backend tests and 184 frontend tests**, contracts/types, source boundaries, lock/credential-pattern checks and the production build. After the budget connection fix, all 14 selected budget/provider/runtime tests passed. Phase 105's GitHub clean install, full verification, container build and read-only HTTP smoke passed. Later pushes superseded some intermediate CI runs; cancelled runs are not passes. The final checkpoint's [GitHub Actions result](https://github.com/DuhItzAniket/SehatSaathi/actions) must be checked at handoff.

Actual packaged HTTP tests exercised Hindi, Kannada, scheme discovery/screening and care navigation. The local generated-audio HTTP check passed transcription, explicit confirmation, duplicate handling and cleared-session rejection. Actual headless Edge completed synthetic recording → editable words → Send → hospital response, the adult-fever source flow and Listen/Stop UI states. The no-speech server explained the unavailability and retained functional typing. Offline, connection reset, delayed retry and late-reply tests used deliberate browser fault injection and passed; they are not measurements of village connectivity.

Twenty repetitions of one generated English clip matched exactly. Processing p50 was 1.6712 s, p95 3.7408 s and maximum 4.6043 s. These figures exclude recording, human review, HTTP, rendering and playback. They do not establish human speech accuracy. The earlier user-reported real-microphone transcription success is separate from automated evidence. Actual pronunciation and speaker sound quality were not evaluated by the browser automation.

Eight real local processes verified aggregate spending limits after a committed-before-exit reservation, restart and retry. This does not establish durability on an unselected cloud host or against disk/power failure. No provider call was made by that test.

Groq authentication and two fixed synthetic text requests passed using the user's confirmed Free-plan account. One generated-audio request returned HTTP 200 but failed exact phrase comparison; that failure remains recorded. The account's data-control settings and audio quota still need verification. Groq chat and microphone processing are **not enabled in the app**, and the key remains in an ignored local file. No collected participant recording/transcript was uploaded.

## Remaining work and constraints

| Workstream | Remaining requirement |
| --- | --- |
| Intent training/evaluation (066–070) | Resolve collected transcript references and grouping, admit samples, freeze splits, then train/evaluate; no fabricated human data |
| Cloud/speech/generation (071–085) | Account-specific processing decision, permitted route, actual language/device tests, source-bound generation and meaning/adversarial/failure evaluation |
| Retrieval (088–092) | Admitted corpus and an evidence-based reason to add embedding/index complexity; then frozen evaluation |
| Accessibility/usability (093, 097–099, 107) | Target-device and actual participant evidence; synthetic engineering checks do not replace these |
| Hosted pilot (100–104, 110) | Select/provision HTTPS host, verify microphone/restarts/rollback and obtain the required release decisions |
| Maintenance/handover (118–120) | Assign actual owners, rehearse with another contributor, archive complete pilot evidence |
| Languages (116, 131–136) | Per-language packs/review and measured speech/device support; Tamil/Telugu and other requested languages remain inactive |

Current source deadlines remain **JSY: 3 November 2026**, **care packet: 27 November 2026**, **explicit emergency navigation: 8 January 2027**. A review deadline is not a promise that a source cannot change earlier. Expired or changed admission evidence disables the corresponding route. No date was extended to keep the presentation working.

No diagnosis, prescription, validated symptom triage, live facility verification, unrestricted cloud answer, automatic benefit submission, general multilingual speech, public deployment or pilot approval is included. Normal startup and the default container keep cloud services disabled. The laptop launcher explicitly enables only local English speech.

## Recovery and continuation

Start again through the launcher after a reboot. Do not change the date, force-enable unavailable languages or paste keys into chat. Keep `.env`, recordings, model files and temporary work outside Git. For a code rollback, stop the demo, use a clean checkout of the chosen documented commit with its matching data/locks, verify it and restart; do not reset over local secrets or user data. Actual cloud rollback rehearsal remains phase 104.

Resume from [STATUS.md](STATUS.md), [ROADMAP.md](ROADMAP.md) and the latest phase record. Run `scripts/release_coverage.py` against the live demo before presenting, and verify each completed phase's push. The evidence and generated test outputs committed here contain aggregate synthetic results only.
