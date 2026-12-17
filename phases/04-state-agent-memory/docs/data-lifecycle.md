# Data Lifecycle — Phase 04 (State and Agent Memory Management)

1. **Create / Write:** Caller supplies `tenant_id` (plus matching `X-Tenant-ID` header when present), key/session, payload, optional `expected_version`, and optional `ttl_seconds`.
2. **Privacy Filter:** Sensitive keys (`token`, `secret`, `password`, `api_key`) inside agent memory payloads and structured JSON logs are masked to `[REDACTED]` before storage/emission.
3. **Read & Freshness Check:** On `GET`, records with `expires_at <= now` are treated as expired, deleted lazily from storage, and rejected cleanly (`404 RECORD_NOT_FOUND`).
4. **Update (Optimistic Concurrency):** State updates check `expected_version` atomically against the stored `version`. Concurrent stale writes fail with `409 VERSION_CONFLICT`.
5. **Retention Sweep & Deletion:** `POST /retention/sweep` removes all expired items across both state and memory tables. Explicit `DELETE /state/{tenant_id}/{state_key}` and `DELETE /memory/{tenant_id}/{session_id}` remove records immediately for privacy/erasure compliance.
