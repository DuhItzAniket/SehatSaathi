# Automated verification

The GitHub Actions workflow runs on pushes to main and pull requests with read-only repository permission and a 15-minute timeout. Official checkout/Python/Node actions are pinned to the exact v6 commit hashes resolved from their public Git repositories on 4 October 2026. No project secrets are required and cloud transcription is explicitly disabled.

The job installs Python 3.12, Node 24, FFmpeg, hashed Python requirements and both exact npm locks. `python scripts/verify.py` runs the same checks locally: source boundaries, OpenAPI drift, backend tests including native media, generated client drift, TypeScript, frontend tests and the production build. Every command must succeed before the next one starts.

The checkpoint tool also performs source and whitespace checks before writing a completed phase. A commit or push failure still requires repair and explicit remote-hash verification; a local phase file alone is not proof that GitHub received the work.

GitHub-hosted execution is a separate result from local verification. Check the repository Actions page for its actual status; do not infer a passing hosted run just because the workflow was committed.

Fresh-source verification on 4 October 2026: an isolated source snapshot installed all three lockfiles into empty dependency directories, then passed 92 backend tests, 26 frontend tests, type checks, contract drift checks, source checks and production build on Windows/Python 3.12/Node 25. This does not substitute for the Ubuntu/Node 24 hosted run.
