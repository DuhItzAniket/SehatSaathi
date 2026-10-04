# Gated voice flow

A deployment enables transcription only when its approval file matches the SHA-256 of its independently reviewed evidence file, its account/purpose/date are valid, the server key exists, the audio decoder is available and an explicitly armed ledger can reserve a complete attempt. The default environment enables none of this.

The capability response supplies the current provider, disclosure version and English/Hinglish disclosure. The UI refreshes availability when opening voice choices. A user must select the recording-consent action before a cloud recording starts. Practice remains entirely local when cloud capability is unavailable. Each recording captures its own mode, language and disclosure version.

`POST /api/transcriptions` accepts binary media and bounded metadata headers. It checks ownership and consent before media decoding, limits concurrent work to two decoders/providers per process, validates media, rechecks ownership/revision and approval, reserves budget, then calls the adapter. Repeated attempt IDs cannot trigger a second provider request. Raw recordings remain in memory; transcript caches are bounded and expire with their owned session.

The returned transcript is always marked for confirmation. It appears in an editable field; no question is sent until the user presses Send. Failed answer requests preserve that transcript. Reset, language change and leaving the page abort upload and invalidate old callbacks. Server results are also discarded if the session/person changes during provider work. An upload already received by a provider cannot be recalled by local cancellation; its reservation remains charged.

## Configuration boundary

Server-only environment variables: `SEHAT_ENABLE_TRANSCRIPTION=1`, `GROQ_API_KEY`, `SEHAT_PROVIDER_APPROVAL_FILE`, `SEHAT_APPROVAL_EVIDENCE_FILE`, `SEHAT_BUDGET_FILE`. Approval uses the `ProviderApproval` JSON schema with date strings and `evidence_id` set to the evidence-file digest. The evidence must document the real account, terms, retention settings, disclosure and approving operator. Never invent these fields just to enable a demo. Keep the files outside Git and do not paste keys into chat.

Current verification uses synthetic approvals, mocked provider transport/route calls and locally generated audio. No real account approval or live transcription has been completed. The running preview therefore continues to offer typed questions and local microphone practice.
