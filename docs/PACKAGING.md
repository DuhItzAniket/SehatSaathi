# Running the packaged app

Phase 040 adds one process that serves the built frontend and `/api` on the same origin. It is still the development preview: reviewed health answers, eligibility decisions and cloud speech are disabled by default.

## Local production build

From the repository root after installing the locks described in the setup runbook:

```powershell
npm --prefix frontend run build
$env:SEHAT_SERVE_FRONTEND='1'
$env:SEHAT_ENABLE_TRANSCRIPTION='0'
.venv/Scripts/python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8787 --workers 1 --no-access-log
```

In a second terminal, run `.venv/Scripts/python.exe scripts/smoke_server.py`. Open `http://127.0.0.1:8787/`. Stop the server with Ctrl+C. Remove the temporary `SEHAT_SERVE_FRONTEND` environment variable before returning to API-only development.

The server requires a built `index.html` and `assets` directory. `/assets` serves generated files with immutable caching. The HTML, API, errors and two public artwork/icon files use `no-store`. Unknown API paths return JSON errors; they never fall through to the frontend. Source files and API documentation are not served in packaged mode.

## Container

With a running Docker engine, use:

```text
docker compose up --build --detach
python scripts/smoke_server.py
docker compose down
```

Compose binds only `127.0.0.1:8787`. The container runs as user 10001 with a read-only filesystem, a bounded temporary directory, dropped Linux capabilities and memory/process/CPU limits. Python runtime dependencies are hash-locked separately from the test dependencies. The build context excludes local dependencies, environment files and private runtime/source material. FFmpeg is installed for bounded validation but no provider is enabled.

Base images use official Node 24 and Python 3.12 Debian tags. Their OS patches are mutable; this is not a claim of a bit-for-bit reproducible image. A release must record the resulting image digest and scan its actual packages. This phase does not publish an image or deploy a public service.

## Origin and hosting constraints

- Keep one worker while sessions and request limits are in process memory. Multiple workers would lose session affinity and need shared session/rate-limit storage first.
- `SEHAT_ALLOWED_HOSTS` is a comma-separated allowlist, defaulting to localhost, 127.0.0.1 and the test client host. Use explicit hostnames for a reviewed deployment; no wildcard is implemented.
- Production requests accept the same origin only. Development separately permits the local Vite origin. Configure trusted proxy handling deliberately when introducing HTTPS; do not trust arbitrary forwarded headers.
- CSP limits scripts and connections to the same origin, denies framing and objects, and allows blob media for local playback. Inline styles support the sphere's measured visual state. Microphone and optional geolocation are limited to this origin and still require browser permission; camera is denied. See [the phase 127 location boundary](privacy/DEVICE_LOCATION.md).
- Access logs are off. Do not enable request-body, authorization-header, transcript or session-replay logging in a reverse proxy or hosting service.
- HTTPS, external access, persistent budget volumes, provider approvals and a public health pilot remain separate release work.

## Evidence, 4 October 2026

- Phase 039's hosted Ubuntu/Node 24 verification succeeded: [GitHub run 37170656756](https://github.com/DuhItzAniket/SehatSaathi/actions/runs/37170656756).
- Phase 040's local packaged server passed health, HTML/CSP, asset caching, disabled-provider and unknown-route smoke checks.
- The browser loaded the production bundle and completed the synthetic “How does this work?” conversation. Its console reported no warning or error. See [the screenshot](qa/packaged-conversation.jpg).
- Docker CLI was present but the local Docker engine was unavailable. Container build and read-only runtime smoke checks are added to CI; inspect the post-push result before claiming that container check passed.

Follow-up verified during phase 041: [phase 040's hosted run 37184980141](https://github.com/DuhItzAniket/SehatSaathi/actions/runs/37184980141) succeeded, including the container build and read-only container smoke test. This supplies the container evidence that was pending when phase 040 was committed.

For a rollback, rebuild a known verified commit with its matching dependency locks and data files. Do not reuse a newer content manifest or provider configuration without a compatibility check. Restarting clears in-memory conversations; it must not reset or recreate an armed provider budget.
