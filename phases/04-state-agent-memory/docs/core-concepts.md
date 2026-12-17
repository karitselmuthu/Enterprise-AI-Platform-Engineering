# Core Concepts — Phase 04 (State and Agent Memory Management)

1. **Short-Term Execution State:** Structured operational checkpoints tied to an `execution_id` or `state_key`, updated atomically with monotonic `version` numbers to prevent lost updates.
2. **Longer-Term Agent Memory:** Keyed session/semantic facts (`episodic`, `semantic`, `preference`) scoped to `(tenant_id, session_id)` with retention policies and privacy filtering.
3. **Optimistic Concurrency:** Passing `expected_version` guarantees concurrent writers cannot silently overwrite newer checkpoints (`409 VERSION_CONFLICT`).
4. **TTL & Active Expiry:** Records whose `expires_at <= now` are treated as expired immediately on read (`404`/`410`) and purged cleanly by scheduled or on-demand retention sweeps.
5. **Privacy Redaction:** Sensitive fields (`token`, `secret`, `password`, `api_key`) are masked (`[REDACTED]`) before writing memory entries or emitting logs.
