# Laptop release coverage review

Phase 106 · 1 November 2026 · AI engineering review, not human or clinical approval.

The running packaged server and the interface were checked against current source admissions. `scripts/release_coverage.py` compares the server language/coverage/version flags with the exact repository admission loaders; it reports speech configuration and refresh deadlines without reading a key or conversation. Run it after starting the demo, especially after updating code or content.

| Feature | Available today | Boundary |
| --- | --- | --- |
| English | Typing, local speech input, optional installed English playback | Transcript must be checked and sent; experimental recognition |
| Hinglish | Roman-script typing | No microphone or promised Hindi pronunciation |
| Hindi | Devanagari typing, help, hospital navigation, supported JSY flow | No Hindi ASR/TTS; separate from Hinglish |
| Kannada | Typing, help, hospital navigation, supported JSY flow | No Kannada ASR/TTS |
| Hospital search | Navigation to Google Maps; optional town/village | No verified hospital directory, beds, GPS distance or suitability recommendation |
| Adult information | Two explicit topics: adult fever and adult cough, English/Hinglish | Source-linked public summaries; no personal diagnosis, prescribing or triage |
| Childbirth support | Published JSY criteria for the admitted Uttar Pradesh government-facility branch | Potential match only; partial document notes and ASHA registration guidance |
| Emergency navigation | Explicit help control and reviewed contact aliases | Not symptom detection or emergency assessment |
| Area/language | Optional authored Karnataka/Bengaluru suggestions; manual choice retained | Not census rankings; GPS hint needs confirmation and does not decide language or scheme eligibility |
| Privacy/recovery | Clear, retry, temporary conversation, explicit language memory | Only language may persist; actual-device/participant studies pending |
| Cloud AI | Three fixed synthetic account checks completed | Not enabled in the application; no participant material transmitted |
| Tamil/Telugu and other requested languages | Planned | Not advertised as usable languages |

## What was actually checked

- Full regression at phase 105: 571 backend and 184 frontend tests, contract/types and build.
- Live coverage report on port 8787: four text languages, local English transcription, six admitted coverage categories, generation and clinical rules disabled.
- The standard no-speech server on 8788 passed the packaged HTTP smoke, including Hindi hospital navigation, Kannada replies and JSY screening.
- Actual headless Edge synthetic microphone recording reached editable words, Send and the hospital-search response. The looping synthetic clip produced repeated words; this tests the journey, not human recognition quality. The visible preview notice correctly described hospital navigation and two adult topics after capabilities loaded.
- The local generated app-help clip matched exactly, silence was rejected, HTTP transcription took 1.719 seconds in one smoke, and a cleared session could no longer transcribe.
- README/current status were corrected to include Hindi and distinguish historical pending notes from today's scope.

## Time-sensitive content

The JSY packet refresh deadline remains **3 November 2026**, the care packet **27 November 2026**, and explicit emergency navigation **8 January 2027**. These dates were read from the actual admission files. Expired/changed evidence disables the corresponding route; do not extend dates without reviewing sources. No source date or clinical approval was changed for this release.

## Groq evidence and remaining gate

The user reported Free-plan access with no paid billing on 1 November. The key was read only by local server-side checking code from the ignored `.env`. Model listing succeeded with the normal HTTP client after the initial urllib request received HTTP 403. Three inference attempts were reserved in an ignored persistent ledger; no automatic retries, billing changes or runtime activation occurred.

| Fixed synthetic check | HTTP | Time | Result |
| --- | --- | --- | --- |
| GPT-OSS 20B, return READY | 200 | 0.469 s | Exact expected word; 18 completion tokens |
| GPT-OSS 120B, return READY | 200 | 1.203 s | Exact expected word; 18 completion tokens |
| Whisper large v3, generated app-help speech | 200 | 0.328 s | Transcript returned; exact phrase comparison failed |

These one-sample checks do not compare answer quality, medical reliability or language accuracy. Actual returned headers reported 1,000 requests/day and 8,000 tokens/minute for each text model, and 2,000 requests/day for Whisper. No audio-specific account quota was established. See [Groq's header definitions](https://console.groq.com/docs/rate-limits) and [model documentation](https://console.groq.com/docs/models).

[Groq's data policy](https://console.groq.com/docs/your-data), read 1 November, describes default non-retention of ordinary inference content with reliability/abuse exceptions of up to 30 days and account controls for zero retention. The actual account's data-control setting has not been verified; zero retention is not claimed. Phase 071 stays pending account-specific retention/audio-quota evidence, and 072-073 stay pending their processing decision and application-level cloud rehearsal. No human voice or private transcript was sent. The local laptop demo does not depend on Groq.
