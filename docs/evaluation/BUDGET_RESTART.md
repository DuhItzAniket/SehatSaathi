# Local budget restart and concurrency rehearsal

Phase 087 · 1 November 2026. The declared host for this checkpoint is the Windows laptop, not an unprovisioned cloud host. Cloud deployment/restart phases remain pending.

Ran `scripts/rehearse_budget.py` with a temporary aggregate-only SQLite ledger under ignored `work/`. No provider was called. A child process committed one reservation and exited abruptly before acknowledging it. A fresh process retried the same attempt and received the duplicate result rather than permission to spend again. Eight real worker processes then competed for the five remaining reservations: exactly five succeeded and 15 were denied. The persisted totals were six requests and 180 audio seconds, matching both caps.

A further fresh process was denied at the cap. A missing ledger failed closed without creating a database, and attempting to arm the existing ledger failed without replacing it. The temporary directory was removed successfully after all workers exited. [Measured output](budget-restart.json) contains only aggregate results, not attempts, sessions or credentials.

The first rehearsal completed its assertions but failed Windows cleanup because SQLite connection context managers commit transactions without necessarily closing the connection. The harness read connection and the ledger's arming connection now close explicitly. Repeating the real-process rehearsal passed including cleanup. The existing budget unit tests passed, followed by all 14 selected budget/provider/runtime tests. Existing transaction and fail-closed behavior are preserved.

This is process-exit persistence, not power-loss simulation, disk durability certification or protection against a user restoring an old ledger snapshot. No cloud filesystem, shared volume, cluster or monetary spend limit was measured. The actual application remains on local speech; this test did not arm its cloud runtime. The separate Groq preflight ledger held only three synthetic request reservations and stays ignored.
