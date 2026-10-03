# Provider reservations

The budget ledger must be explicitly armed by an operator with positive per-unit caps and an expiry. Runtime opens an existing SQLite file in read/write-only mode; it never creates or resets a missing ledger. Re-arming an existing file fails. An ephemeral host therefore disables cloud calls after storage loss until a deliberate new budget is approved.

Each provider attempt reserves its worst-case units before transmission. Audio uses a full 30-second and one-request reservation per attempt. Multi-unit updates and the request UUID are written in one immediate transaction with full synchronization. Concurrent workers cannot independently spend the same remaining units. A repeated UUID and identical charge returns false, which the caller must not treat as permission for another provider request.

Reservations remain charged on timeout, cancellation, crash and unknown provider outcome. There is no automatic refund or retry. This intentionally underuses a cap instead of guessing whether a failed response was billed. The ledger stores only random attempt IDs and aggregate units, never session IDs, prompts, transcripts or audio.

Caps limit application usage, not a monetary guarantee. Review current provider pricing and account-level spend limits separately before activation. No budget has been armed for the running preview. Protect the ledger from rollback/restoration and use persistent storage; an old snapshot can lose accounting history. A deployment must remain single-owner for that ledger.
