# Provider data boundary

All cloud modes are disabled by default. An API key alone is insufficient. A deployment operator must supply current, account-specific preflight evidence, approved purpose, disclosure version and expiry, and explicitly enable that mode. Trusted evidence IDs refer to reviewed deployment records, not arbitrary browser input. Code cannot certify an operator assertion; the real approval artifact remains part of release evidence.

## Generation

The typed conversation route has no external generator. Future free public-demo generation accepts a topic ID from a controlled catalogue and constructs its payload from the curated question and admitted source excerpts. It accepts no raw question, transcript, session history or beneficiary facts. Redaction does not make a personal narrative eligible. Unknown topics and missing/changed evidence fail closed. A generator and its output-validation path are later phases.

Phase 081 now supplies the independent [reference validator](GENERATION_VALIDATION.md). Prepared public contexts carry exact record digests and jurisdiction; model citations must resolve within that context and pass admission again after generation. Its internal result is not a displayable answer. Provider integration, critical-fact/meaning checks and activation are still separate work.

Google's [Gemini API terms](https://ai.google.dev/gemini-api/terms), checked 4 October 2026, restrict sensitive/confidential/personal information in unpaid services and describe product improvement and human review. Account, region and service terms must be rechecked before activation. No real account preflight has been completed here.

## Transcription

Audio has a separate authorization path: approved Groq account and purpose, explicit personal-audio permission in the preflight, a current disclosure version, consent for that recording, owned session, validated media and an available budget. No provider fallback is automatic.

[Groq data documentation](https://console.groq.com/docs/your-data), checked 4 October 2026, describes possible reliability/abuse retention up to 30 days, account controls for zero data retention, and US storage. Do not claim zero retention without checking the actual account. No audio has been sent during this phase.

Secrets stay in server environment configuration. Do not include keys, account screenshots, raw audio or narratives in Git or diagnostic logs.
