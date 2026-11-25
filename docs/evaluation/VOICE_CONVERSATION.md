# Voice conversation checkpoint

Updated 2 November 2026. AI-authored engineering record; no native-speaker or clinical approval is claimed.

## Behavior

After explicit advance consent, the sphere records one turn, ends after 3.5 seconds of quiet following sustained audio activity, transcribes through the deliberately selected service, and sends once. The assistant speaks locally, waits for actual playback completion plus a 500 ms gap, then opens the microphone again. It never deliberately records during playback. Say stop while listening or use the visible End voice conversation button at any time. Talking over the assistant is not supported.

A generic symptom request offers care navigation or the existing general adult-information choices. It does not infer age, diagnose, prescribe or assess urgency. For hospital navigation, a short place-like answer proposes the town/village; near me leaves the search area unspecified. The assistant reads the proposal and requires yes before opening Google Maps in the same tab, ending the session. No changes the place. Only the selected place enters the Maps URL. The manually operated new-tab link remains separate.

The current JSY discovery/screening question exposes the same canonical choices to both buttons and voice. Only its exact label, a listed alias or a numbered option matches. Unknown or ambiguous choices ask again; not sure adds no fact. Language, browsing location and symptom text never supply eligibility facts. Kannada component review/admission hashes were refreshed after an explicitly labelled AI mapping review; no human approval flags changed.

## Bounds and privacy

Each recording is at most 30 seconds/4 MiB. Ten seconds without sustained detected sound discards capture without upload. Errors, ten recording attempts, ten minutes, End, Clear, changing language or leaving/hiding the page end automatic listening. Opening privacy, coverage or emergency panels stops it too. Failed answer submission restores editable recognized words. Capture cancellation and playback generations suppress late results. No raw voice or conversation history is persisted by this change. Groq consent covers each recording in the selected session; the existing server request/budget limits still apply.

The controller uses local exact command/option matching, not a local language model or RAG. This avoids guessing structured facts from loosely similar phrases. It cannot resolve arbitrary pronouns, remember a medical history or handle unrestricted dialogue. Playback uses installed local voices or the bundled eSpeak engine (see LOCAL_PLAYBACK.md); pronunciation and native comprehension are unmeasured.

## Verification

- Unit regressions cover audio-completion ordering, stopping late playback, context-dependent place/medical-menu handling, canonical option selection, failed-send recovery, ten-turn/ten-minute limits and initial-silence discard.
- Packaged Edge with a generated English microphone clip, actual Groq transcription and actual local playback completed one upload and one backend turn, then started the microphone a second time. End stopped it before another upload. The instrumentation observed no microphone start while the sphere reported speaking. This is not acoustic echo or human comprehension testing.
- A separate browser harness uses 11 synthetic transcript responses and accelerated mock playback, with real backend answers/rules. It covers fever → hospital → Bengaluru → no → near me → yes, then scheme → Uttar Pradesh → start → yes → government PHC. Only two chat turns were sent; follow-ups stayed in their active contexts. Maps was intercepted with a synthetic destination. The result facts were delivery_state IN-UP, pregnancy_delivery true, delivery_facility government_phc.
- Harness development exposed a synthetic SpeechSynthesisVoice mismatch and a stale expected heading; both fixtures were corrected. An unintended generated-audio attempt during failed harness cleanup is not participant data. Cleanup now stops voice mode before removing transcript interception.

Run scripts/browser/voice-conversation.js only in an isolated fake-microphone browser with the English consent panel open. Run scripts/browser/voice-followups.js against the loopback demo for the injected dialogue checks. Neither establishes Hindi/Kannada ASR accuracy.

The 320 px browser layout had no horizontal overflow and a 48 px End button. Voice replies keep the sphere in view rather than automatically scrolling to the transcript.

## Remaining work

Rehearse with the actual laptop speakers and microphone, including quiet speech and background noise. Native pronunciation, real phones, low bandwidth, barge-in, Tamil, source-bound generation and participant evaluation remain separate work. The local engine is a basic voice and its first download is large; this is a laptop demonstration, not a rural production release.
