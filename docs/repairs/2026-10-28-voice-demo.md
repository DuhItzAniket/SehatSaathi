# Repair: recording state and repeatable laptop demo

28 October 2026. User priority: a laptop demonstration on 29 October and a working Tap to Speak flow. This repairs phases 121–122; it does not complete phase 130 or change its acceptance criteria.

## Diagnosis and change

The development app uses React StrictMode. Its effect-cleanup rehearsal incremented the recorder callback generation without incrementing the reducer generation. Starting a recording then dispatched callbacks with a different generation, so the reducer discarded recording/transcript/error events. The screen could remain in the permission state even when capture had begun. Start/reset events now carry the same explicit generation as callbacks. Cleanup still invalidates late work and releases media; StrictMode is retained.

The speech environment and pinned tiny model were installed, but ordinary startup defaults to speech disabled. The new `scripts/demo.py` and `Start Demo.cmd` explicitly start a packaged localhost app with local English speech. Startup checks model/decoder availability, builds current source and verifies advertised local-English capabilities before opening the browser. It refuses occupied ports, starts no cloud provider, and terminates only its own server on Ctrl+C/startup failure.

The optional synthetic HTTP smoke still expected the old phrase “Tap the sphere” after phase 055 simplified that answer. It now compares against the current English help catalogue. The corrected check continues to require a successful owned turn, explicit transcript confirmation, session clear and rejection of subsequent uploads.

## Evidence

- Local worker/HTTP checks used newly generated English speech, not participant audio: exact synthetic transcript, rejected synthetic silence, explicit confirmation, repeat-upload behavior and rejection after clearing passed. One packaged-server run took 1.359 seconds for the HTTP transcription of a 4.908-second synthetic clip; this is a single observation, not a performance or human-accuracy claim.
- Browser testing used installed Edge and a generated WAV as a fake microphone. The development UI moved from consent to Listening with a timer, then editable recognized words. Editing and sending produced the actual help answer. Listen entered the browser speaking state with Stop controls; the local English voice catalogue was present. Clearing removed the conversation.
- A regression test mounts the recorder under StrictMode, captures/reviews words, resets and starts practice capture again. Existing late-upload cancellation and track-release tests remain in place.

- The packaged browser repeated the recording/review/edit/Send/help-answer journey successfully under the production headers, then cleared it. The frontend had no horizontal overflow at the tested 1280px viewport.
- The launcher passed its real prerequisite check, built and started the app, refused an already occupied port without stopping the existing demo, and restarted successfully after an interrupt released port 8787. No API key was needed. A local shortcut was placed in the user's delivery folder; its machine-specific target is outside Git.
- `scripts/verify.py` passed: 540 backend tests, 173 frontend tests, source/privacy and review/admission checks, contract/type parity and production build. The existing non-failing Starlette/httpx deprecation warning remains. The actual local speech smoke passed both development and packaged API ports. Final whitespace/source-boundary checks passed.

The user subsequently rehearsed the normal-browser microphone flow on this laptop and reported **“Yes, my words appear”** on 28 October. This is a user-reported capture-to-transcript check; no recording or transcript was collected, and it is not an independently measured accuracy result. Real-microphone Send/playback was not reported. The participant collection remains outside Git and was not used in the automated tests.

GitHub CI passed for repair commit `ef58705908d3b2c05090499dda1ac7b15ab5a41e`, including the workflow's container verification: [run 40648015374](https://github.com/DuhItzAniket/SehatSaathi/actions/runs/40648015374). Its pushed hash matched local HEAD. This later documentation update records the user's rehearsal and CI result without changing application code.

## Rollback and continuation

The commit containing this record is the change inventory. Revert it to restore the previous startup and recorder behavior; the local model and original participant files are not modified. Phase 130 remains the next Hindi text checkpoint, with separate language/scheme review, contract and browser evidence required. English-only speech remains explicit.
