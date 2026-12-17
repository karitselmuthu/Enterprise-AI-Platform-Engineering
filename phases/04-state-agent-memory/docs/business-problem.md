# Business Problem — Phase 04 (State and Agent Memory Management)

## Why We Need This Layer

Orchestration workflows and compute tasks (Phases 02–03) lose progress across restarts if state lives only in process memory. Furthermore, AI platform agents need structured separation between **short-term execution state** (workflow checkpoints, optimistic lock versions) and **longer-term contextual memory** (conversation facts, user preferences) governed by tenant isolation, privacy redaction, retention TTLs, and explicit erasure.

Without a dedicated state and memory layer:
- Paused workflows cannot survive container/process restarts cleanly (`B-03` restart recovery).
- Concurrent writers overwrite state silently without version checks.
- Sensitive tokens or PII stored in agent memory persist indefinitely instead of honoring retention limits and deletion requests.

## Target Use Case

Provide independent services on port `8004` for:
1. **State Service:** Durable CRUD with optimistic concurrency control (`expected_version`), TTL expiry, and checkpoint reconstruction.
2. **Memory Service:** Tenant-scoped contextual memory CRUD with automatic redaction of sensitive keys, retention TTL sweeps, and explicit right-to-erasure purge.
