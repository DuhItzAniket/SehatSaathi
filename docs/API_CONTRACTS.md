# API contracts

Pydantic models are the source of truth. `scripts/export_openapi.py` exports a deterministic contract with cloud providers disabled. Successful response schemas require serialized default fields, matching actual envelopes; documented error responses match the safe error handler.

Regenerate after a backend contract change:

```text
python scripts/export_openapi.py
npm --prefix tools/contracts ci
npm --prefix frontend run api:types
npm --prefix frontend run typecheck
```

Use the project Python environment. Commit `docs/openapi.json` and `frontend/src/generated/api.d.ts` together with the implementation change. Backend tests compare the saved OpenAPI to the current app; CI also regenerates TypeScript and checks the diff.

The app uses generated aliases for answers, evidence, sessions, transcripts, capabilities and language IDs. TypeScript types do not validate network data: the API client separately rejects malformed responses and verifies request/session/language identity before exposing results.

The exact generator lock is isolated in `tools/contracts`. Its current TypeScript 5 peer requirement conflicts with the app TypeScript 7 compiler, so each uses its supported toolchain. No forced peer dependency override is used.
