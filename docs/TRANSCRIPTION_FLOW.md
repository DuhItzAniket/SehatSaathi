# Gated voice flow

Transcription is disabled by default. An operator can explicitly select one engine. Errors never select another engine automatically.

## Available configurations

- **Local Whisper:** experimental English transcription on the computer running the app. Startup verifies pinned model hashes and loads the isolated CPU worker. No cloud key, account approval or billable-provider ledger is needed. See [LOCAL_SPEECH.md](LOCAL_SPEECH.md) for the optional install, settings and synthetic smoke command.
- **Groq:** cloud transcription remains disabled until its approval file matches independently reviewed evidence, account/purpose/dates are valid, the key and decoder exist, and an explicitly armed ledger can reserve a complete attempt. Local mode does not satisfy or bypass any cloud prerequisite.

The capability response supplies mode, provider, supported transcription languages, disclosure version and translated disclosures. The UI checks these fields and refreshes availability when opening voice choices. The user sees the active mode's explanation before selecting the recording-consent action. If the selected language has no transcription, typing and explicitly labelled on-device microphone practice remain available. Each recording captures its mode, language and disclosure version. Adding another language requires its own supported-language entry and disclosure as well as evaluation.

## Request lifecycle

`POST /api/transcriptions` accepts bounded binary media and metadata headers. It checks ownership and mode-specific consent before decoding, takes a concurrency slot (one local job or two cloud jobs per process), validates media, rechecks ownership/revision and authorization, then reserves cloud budget where applicable. Only then does it call the chosen adapter. Repeated attempt IDs cannot trigger a second job. Raw recordings remain in memory; transcript caches are bounded and expire with their owned session.

While a job runs, the route watches for disconnect, expiry, clear and beneficiary changes. It cancels the job and releases capacity when those occur. The local adapter kills and waits for its child on cancellation/timeout. An upload already received by a cloud provider cannot be recalled; its reservation remains charged.

The transcript is always marked for confirmation. It appears in an editable field; no question is sent until the user presses Send. Failed answer requests preserve that transcript. Reset, language change and leaving the page abort upload and invalidate old callbacks. No personal text or recordings are written to application logs or durable conversation storage.

## Cloud configuration boundary

Server-only variables: `SEHAT_ENABLE_TRANSCRIPTION=1`, `SEHAT_SPEECH_ENGINE=groq`, `GROQ_API_KEY`, `SEHAT_PROVIDER_APPROVAL_FILE`, `SEHAT_APPROVAL_EVIDENCE_FILE`, `SEHAT_BUDGET_FILE`. The engine defaults to `groq` for compatibility with prior configured deployments, but the enable flag and all approval checks still apply. Approval uses `ProviderApproval` with date strings and `evidence_id` equal to the evidence-file digest. Evidence must document the real account, terms, retention settings, disclosure and approving operator. Never invent these fields to enable a demo. Keep them outside Git.

Cloud verification uses synthetic approvals and mocked provider calls. No real account approval or live cloud transcription has been completed. Local CPU inference and the owned API path have been exercised with generated English speech; this does not establish human speech quality or clinical readiness.
