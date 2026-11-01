# Demo dependency and source audit

Phase 105 · work begun 29 October, verified again 1 November 2026. Independent release engineering for the laptop demo; private-host deployment/rollback checkpoints remain separate.

The initial live advisory queries found outdated development tooling and Python dependencies. Applied targeted updates while retaining exact versions and integrity hashes:

| Dependency | Previous | Updated | Scope |
| --- | --- | --- | --- |
| Vite | 8.3.2 | 8.3.5 | Frontend development/build |
| Vitest | 4.1.11 | 4.1.12 | Frontend tests, including matching mocker packages |
| Undici | Existing affected 7.x lock | 7.30.1 | Transitive development dependency |
| certifi | 2026.7.22 | 2026.10.19 | API and optional speech environments |
| opentelemetry-api | 1.45.0 | 1.45.1 | API dependency |
| filelock | 4.0.10 | 4.2.1 | Optional speech environment |
| pypdf | 6.10.0 | 6.21.2 | Optional source extraction; not the production API |

Primary published notices checked include the [Vite Windows editor issue](https://github.com/advisories/GHSA-587h-7wmj-h5pm), [Vitest mock registration issue](https://github.com/advisories/GHSA-qxg6-89mg-rqv8), [Undici TLS issue](https://github.com/advisories/GHSA-2m5v-pch6-74hx), [certifi root-store update](https://github.com/advisories/GHSA-6q48-6c7w-9gw2), and [OpenTelemetry parser issue](https://github.com/advisories/GHSA-xcq7-p3pf-p88h). The remaining updates follow the actual pip-audit advisory/fixed-version results. No old source extraction or approval date was silently regenerated.

## Executed checks

- `npm audit --json`: frontend and contract-tool locks both report zero known vulnerabilities after updating.
- `uvx pip-audit --disable-pip --no-deps -r <lock>`: API development/runtime, local speech and optional source lockfiles all report zero known vulnerabilities after updating. These are time-specific database queries, not a guarantee of vulnerability absence. The audit tool's generic hash recommendation remains visible; every committed Python entry already carries SHA-256 hashes.
- Installed the updated API/source and isolated speech dependencies from hashed locks. The initial `python -m pip check` was unavailable in the uv environment; `uv pip check` succeeded for both actual environments.
- The full verification command checks contracts, admissions, backend/frontend behavior and build. `scripts/audit_release.py` now checks lock integrity and credential-like values in tracked source and the built client, printing no matched values. It is a bounded pattern scan, not a penetration test or a claim about Git history.
- Local synthetic speech still transcribes the fixed English clip and rejects silence after the worker dependency update. No participant audio was used.

The updated test runner exposed a timing assumption in the scheme-focus test. It now waits for the post-render focus effect before asserting focus on the same heading; the accessibility assertion remains required. No production focus logic was changed.

## Build-context boundary

The container context now explicitly re-excludes `data/**` before allowing the named public configuration directories. Raw sources, recordings and local model weights are excluded separately. The CI container smoke asserts those private/runtime directories are absent and the Hindi admission is present. This prevents an ignored local data file from entering a future image just because its parent directory was allowed. No image is publicly published by this task.

The checkpoint records local results; the final GitHub Actions run supplies the clean-install/container evidence. The repository keeps its existing non-failing Starlette/httpx test deprecation warning. Operating-system libraries, browser binaries and human operational review are outside this dependency query.

## Resumed checkpoint verification — 1 November

The full suite passed again: 571 backend and 184 frontend tests, contracts/types, production build, lock checks and zero credential-pattern matches. The packaged HTTP smoke passed on loopback port 8788. The previous GitHub run failed because its smoke assertion still expected three languages after Hindi was admitted; the assertion now expects four and exercises an actual Hindi hospital-navigation request. This is a smoke-fixture repair, not a suppressed failure. The 29 October advisory query results above retain their actual date. Docker Desktop was unavailable locally, so container verification is delegated to the repository's existing GitHub Actions job and its result must be checked after push.
