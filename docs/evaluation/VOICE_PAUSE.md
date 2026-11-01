# Automatic pause stop for voice input

Phase 137 · 1 November 2026. The previous recorder stopped manually or at 30 seconds. Transcribed recording now also stops after about 3.5 seconds below an audio-level threshold once sustained activity has been heard. Initial silence and brief clicks do not arm the pause timer. Resumed sound resets the quiet period. The default microphone practice mode remains manual.

The browser computes RMS locally from the existing audio analyser, using a 2,048-sample window, a 0.018 activity threshold and at least 250 ms of sustained activity. These are engineering settings, not a trained speech detector. A noisy room can keep the timer open; a very quiet speaker may never arm it. Suspended/unavailable audio analysis retains manual Stop and the 30-second maximum. Context resume is requested without blocking recording. No audio is sent to another service to decide when to stop.

Stopping finishes capture and follows the existing consented transcription route. It does not send a question. Editable words and the separate Send button remain. Microphone tracks, timers and audio context are released on stop, reset or departure. The English consent panel explains the pause; a Roman Hinglish hint is prepared for a later enabled speech route without enabling that language today.

## Verification

- Full suite passed 571 backend and 190 frontend tests, contracts/types, production build and source/lock checks.
- Added initial-silence/click, exact quiet interval, resumed activity, continuous noise and invalid-value cases. Recorder integration verifies completion once, resource release, practice behavior and cancellation. Existing time/size caps remain checked.
- Actual headless Edge used a generated app-help phrase with two seconds of initial silence and ten seconds of trailing silence. Capture uploaded once after 9,748 ms from consent, without clicking Stop. That elapsed value includes initial silence and speech; it is not the quiet threshold. Editable words appeared, no question request occurred before confirmation, and manual Send produced one answer.
- `scripts/browser/pause.js` repeats the synthetic UI assertions. The artificial microphone fixture stays in ignored work files; no participant audio was used.

No actual noisy-room or quiet-speaker accuracy rate is claimed. This is turn-based capture with transcript review, not Gemini-style continuous conversation, interruption handling or automatic answer playback.
