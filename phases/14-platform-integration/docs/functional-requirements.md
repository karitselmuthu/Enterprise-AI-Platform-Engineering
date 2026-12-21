# Step 03 — Functional Requirements (`14-platform-integration` — Gate E)

| ID | Requirement | Observable Pass Condition |
|---|---|---|
| `FR-14-001` | Compose all `01`–`13` platform layers without duplicating layer logic | `PlatformRuntime` initializes and reports readiness across all 13 layers |
| `FR-14-002` | Execute authenticated ingress (`01`) -> workflow/runtime (`03 -> 02`) preserving correlation ID | `/api/v1/requests` returns `202` and matching `X-Correlation-ID` |
| `FR-14-003` | Enforce security & guardrails (`10`) before AI retrieval, inference & agent tools (`07 -> 08 -> 09`) and sanitize output (`10`) | Unauthorized/injection inputs fail safely (`401`/`403`/`PROMPT_INJECTION_DETECTED`) with zero downstream tool mutations |
| `FR-14-004` | Persist versioned state (`04`), idempotent async events (`05`), and invalidated cache (`06`) | Duplicate event delivery triggers once and stale cache refreshes on invalidation |
| `FR-14-005` | Capture redacted correlated spans & quality evaluation (`11`) across every layer | `GET /telemetry/traces?correlation_id=...` shows sanitized trace with zero raw secrets/emails |
| `FR-14-006` | Checkpoint active state & verify regional failover/recovery (`12`) | Simulated primary outage shifts to secondary and recovers within `rto_seconds` |
| `FR-14-007` | Attribute AI inference tokens & compute seconds (`13`) per tenant & model | `GET /finops/budgets/{tenant_id}` reflects accurate spend and budget status |
