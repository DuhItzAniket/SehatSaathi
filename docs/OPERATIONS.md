# Operator runbook

This runbook covers the local preview. No cloud account, paid budget or public deployment is needed to run it. Commands start from the repository root. Use synthetic product questions during verification.

For the prepared laptop demo, use **Start Demo.cmd** after setup. It starts the built interface/API with local English speech on port 8787. See [LAPTOP_DEMO.md](LAPTOP_DEMO.md) for rehearsal, restart and troubleshooting instructions. The ordinary startup below keeps transcription disabled unless configured.

## 1. Install and start

Prerequisites: Git, Python 3.12, Node 24 with npm, FFmpeg and ffprobe on PATH. CI uses Ubuntu 24.04; development has also passed on Windows with Node 25. Do not install dependencies with `--force` or ignore hash failures.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip install --require-hashes -r requirements.lock
npm --prefix frontend ci
npm --prefix tools/contracts ci
.venv/Scripts/python.exe scripts/operate.py preflight
.venv/Scripts/python.exe scripts/verify.py
.venv/Scripts/python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001 --no-access-log
```

In a second terminal: `npm --prefix frontend run dev -- --host 127.0.0.1`. Open `http://127.0.0.1:5173/`. Use Ctrl+C in each server terminal to stop it. The Vite proxy expects the API on port 8001; do not stop an unrelated service to free port 8000.

### Linux/macOS shell

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.lock
npm --prefix frontend ci
npm --prefix tools/contracts ci
.venv/bin/python scripts/operate.py preflight
.venv/bin/python scripts/verify.py
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001 --no-access-log
```

Use the same npm dev command in a second terminal. The macOS shell commands are conventional equivalents; macOS device testing has not been performed. If a dependency install fails, check the supported runtime and lockfile before changing versions. Source code, lockfiles and generated API types must be reviewed together.

For a single-origin build or Docker, follow [PACKAGING.md](PACKAGING.md). One API worker is required until shared session/rate-limit storage exists. The single-process global session creation limit also makes this preview unsuitable for a public population-scale deployment.

## 2. Verify a change and record a checkpoint

Run `python scripts/verify.py` using the virtual environment interpreter. It checks source boundaries, OpenAPI drift, backend tests, generated client types, TypeScript, frontend tests and the production build. For packaging changes, start the packaged server and run `python scripts/smoke_server.py` too. Review the rendered UI when its behavior or styling changes.

If an API schema intentionally changed, first run `python scripts/export_openapi.py` and `npm --prefix frontend run api:types`, inspect both diffs, then run verification. A failing generated-file check is not fixed by deleting the check.

Record the actual result with `scripts/checkpoint.py PHASE --summary ... --verification ... --limitations ... --message ...`. It stages all current work; inspect `git status --short` first. The script commits, pushes and compares the remote main hash with HEAD. Stop and repair a failed push before starting another phase. Check the hosted Actions result after pushing. A queued run is not a passing run.

Current Starlette test-client deprecation warnings are visible and non-failing. They do not establish a runtime failure; a future dependency update should move to the documented compatible client rather than suppress the warning.

## 3. Add or withdraw content

1. Create an acquisition entry with the exact document URL, publisher, version, retrieval date, file digest, intended use and permission evidence. Preserve the original bytes in an excluded source store. Public availability alone does not establish redistribution rights.
2. Inspect extracted text against rendered pages, including tables, notes, negation, dates, units and exceptions. Map each draft claim or rule field to a page/section. Unknown evidence stays unknown.
3. Obtain the appropriate independent scheme or qualified clinical review, plus language review for translated copy. Record reviewer identity and role through the project's actual review process. Do not generate fictional approvals to satisfy a schema.
4. Prepare a `KnowledgeRecord`; compute `record.digest()` only after all text, scope, dates and provenance are final. The review must bind that digest. Keep controlled evidence IDs and reviewer roles in the manifest. [CONTENT_ADMISSION.md](CONTENT_ADMISSION.md) explains its limits.
5. Run `python scripts/operate.py audit-content --manifest PATH`. It prints counts and rejection reason codes without reproducing content. A zero-record result means no admitted coverage. This command checks metadata; it does not replace review or integrate the corpus into the conversation route.
6. Run admission, rule and retrieval tests with synthetic fixtures. Wire a real capability only in its designated implementation phase and only after the complete evidence packet and critical cases pass. Current `/api/turns` still serves local preview cards.
7. If a source is withdrawn, conflicts, expires or changes, mark the record conflicted or remove its approval, disable the dependent capability, rebuild and verify the unavailable behavior. Preserve provenance and the issue record. Text or metadata changes invalidate the previous digest and require renewed review.

The maintainer must assign real content, language and operations owners before release. These roles are unassigned in the preview; this document does not invent their names.

## 4. Prepare cloud speech without enabling it accidentally

`python scripts/operate.py preflight` checks the decoder and local runtime configuration. It never makes a provider request and never displays keys. `transcription_available: false` is the default preview state. Optional local English speech has its own verified model/worker setup in [LOCAL_SPEECH.md](LOCAL_SPEECH.md); it does not need the cloud account or budget steps below.

Before enabling cloud speech, complete the actual account review described in [PROVIDER_POLICY.md](PROVIDER_POLICY.md): current model access, account terms, permitted personal-audio processing, retention settings, applicable region, quotas, cost limits and disclosure. Consult the linked primary provider documentation again at activation time. Store account evidence and secrets outside Git. Do not paste keys or private account screenshots into a phase record.

The approval JSON must match `ProviderApproval` in `backend/app/provider_policy.py`. Its fields are `provider`, `purpose`, `account_reference`, `evidence_id`, `reviewed_on`, `expires_on`, `personal_audio_allowed`, and `disclosure_version`. For this adapter the provider/purpose are `groq`/`transcription`. Dates are ISO dates; `evidence_id` is the SHA-256 of the independently reviewed evidence file. There is deliberately no pre-approved example file.

Create a ledger only after an operator has selected caps and expiry. This command refuses to overwrite an existing ledger:

```text
python scripts/operate.py arm-speech-budget --file ABSOLUTE_PRIVATE_PATH --requests APPROVED_REQUEST_CAP --expires APPROVED_ISO_TIMESTAMP_WITH_TIMEZONE
python scripts/operate.py budget-status --file ABSOLUTE_PRIVATE_PATH
```

Each request reserves 30 audio seconds. A cap is a usage bound, not a currency guarantee. Never delete, recreate or restore an older ledger to recover used quota. The ledger's parent directory must already exist and have appropriate permissions. In containers, an approved ledger requires a dedicated writable persistent directory; the default read-only preview mounts none.

Only after those prerequisites are met, configure the server-only variables listed in [TRANSCRIPTION_FLOW.md](TRANSCRIPTION_FLOW.md) using the host's secret configuration. Run preflight, restart the server, inspect `/api/capabilities`, and perform an explicitly consented synthetic recording. Do not assume a true preflight proves real endpoint access, accuracy or language quality. Record the measured live result separately. The current project has not completed that live test.

## 5. Disable speech or handle an incident

1. Set `SEHAT_ENABLE_TRANSCRIPTION=0` and restart the owned service. For an urgent stop of new cloud reservations, run `python scripts/operate.py disarm-budget --file ABSOLUTE_PRIVATE_PATH`. This preserves accounting history and does not control the local worker. Already-transmitted cloud audio cannot be recalled.
2. Verify `/api/capabilities` reports transcription disabled and the UI offers typing/local practice. Test with a synthetic question. A restarted process clears its ephemeral sessions.
3. If a key was exposed, revoke it through the provider's own account controls. Record the incident time, affected code/config version, provider mode and remediation. Keep personal text, recordings, keys and authorization headers out of the issue.
4. For inaccurate source content, withdraw the specific record and dependent capability as described above. Do not silently replace it with generated advice.
5. Record cause, bounded impact, actions, tests and the conditions for re-enabling. A real privacy/clinical incident requires the responsible human owners and applicable review; no such incident has been claimed here.

## 6. Roll back and resume

Select a known verified commit and review its dependent migrations and data versions. Prefer a fresh checkout, rebuild its matching locks/data, and run verification before replacing the owned service. Keep the active provider ledger separate; rolling it back can erase reservations and permit overspending. Leave providers disabled during recovery.

Verify health, capabilities, synthetic typing, fresh sessions and the UI's limits. Record the restored commit, build digest when available, data version and actual results. A rehearsal on the eventual host is a later phase; writing these instructions does not claim that rehearsal happened.

To resume development, read `AGENTS.md`, `docs/ROADMAP.md`, the latest phase record and `git status`. Continue the next unblocked checkpoint. Preserve unresolved human-review and device-test gates, and document any independent work performed around them.

## 7. Refresh emergency contact navigation

Read [the admission record](sources/emergency/NAVIGATION_ADMISSION.md) before changing this route. Revisit the official MHA ERSS source and record what was actually checked. Review every changed alias and both answer strings, keeping English playback equal to its display answer. Recompute the canonical digest with `backend.app.emergency_navigation.content_digest` over the rule JSON, `emergency_india` source object and the `emergencyNavigation` answers keyed by `en` and `hi-en`. Record the reviewer/method honestly and set a documented maintenance window; never extend dates or recompute a digest as a substitute for review.

Run `python scripts/verify.py`, inspect the contact flow and restart the API with matching code/data. Files are deployment inputs, not hot-editable configuration. Confirm `explicit_emergency_navigation` is present only with valid review evidence and `clinical_rules_enabled` remains false. Removing the review or letting it expire withdraws this route; restart after deliberate content withdrawal and verify the result. The existing manual emergency control remains available. Do not place real emergency calls during testing.

## 8. Maintain the first scheme rule

Follow [SCHEME_SCREENING.md](SCHEME_SCREENING.md) for source refresh, digest review, withdrawal and synthetic API checks. Phase 061 admits only published JSY criteria for the stated Uttar Pradesh government-facility branch. The `jsy_up_public_screen_api` capability describes the backend endpoint; the guided chat questions are phase 062. Current local implementation and payment approval are not established. Keep source limits visible with each result and do not import unresolved fields from the inactive JSY drafts.
