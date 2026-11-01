# Groq speech demo decision

Decision recorded 2 November 2026 in India (1 November UTC). The project owner supplied a Groq account, confirmed the Free plan with no paid billing, and explicitly requested working English, Hindi and Kannada voice for the laptop demo. This is an engineering activation decision for newly consented demo recordings, not independent clinical/native review or permission to upload the collected participant dataset.

The API key remains in the ignored local .env file. Explicit `--speech groq` startup selects the provider; no key-driven automatic activation or fallback occurs. Every recording requires the visible provider notice and user action. Local English remains a separate launcher choice. Ordinary unconfigured startup stays disabled.

Official documentation checked 2 November local time:
- https://console.groq.com/docs/speech-to-text — fixed transcription endpoint, multilingual whisper-large-v3, ISO language hint.
- https://console.groq.com/docs/your-data — ordinary inference is not retained by default; reliability/abuse logs may retain inputs and outputs up to 30 days, longer when legally required. Zero-retention account controls are not verified.

The notice states possible retention, automatic submission, experimental recognition and avoiding personal details. Hindi and Kannada notices are AI-authored meaning equivalents, not native-reader approvals. English and Hindi/Kannada hints are en/hi/kn; Hinglish omits the language hint. Tamil is not enabled because its response/UI path is not yet implemented. A multilingual provider model alone does not establish measured accuracy.

The demo budget permits at most 50 new transcription attempts and 1500 reserved audio seconds before 4 November 2026 00:00 UTC. Each attempt reserves 30 seconds even for shorter recordings. Existing SQLite reservations survive restarts and are never automatically replaced or reset. Provider account quota may stop requests earlier. No paid billing is enabled or changed. No automatic provider retries.

Consent applies to each new recording. Raw audio is not saved by SehatSaathi; temporary session transcripts expire or clear. Cancelling cannot retract audio already delivered to Groq. Do not use this demo for names, ID numbers, personal patient histories or the supplied participant recordings.

Verification results are appended after execution. Mocked provider checks establish transport and language routing only; generated-voice live checks are synthetic. No actual-user word-error rate or native comprehension result is claimed.

## Executed verification

The actual isolated Edge browser used generated English app-help audio with leading/trailing silence. Groq returned a transcript and the app automatically obtained one answer: stop at 9881 ms, exactly one upload and one turn, no Stop or Send click. This consumed one demo reservation. Language-hint transport, localized consent capability, default-disabled behavior, cancellation and restart-persistent caps have synthetic regression tests. Frontend tests cover each of the four available language IDs and manual retry after a failed automatic send. Real Hindi/Kannada microphone recognition remains unmeasured; the user agreed to rehearse, but no outcome has been supplied. No collected participant recording was used.

The actual 360px Edge UI also showed the Hindi and Kannada Groq notices and automatic-submission wording, then returned Maps actions for fictional typed hospital searches. Neither page overflowed horizontally. The Kannada notice scrolls vertically within its dialog. Screenshots were inspected; this check uploaded no audio. Reproduce with `scripts/browser/cloud-languages.js` in the isolated Playwright CLI session.
