# Acceptance Criteria — Compute and Runtime

> **Phase:** `02-compute-runtime`

| ID | Linked Requirements | Measurable Exit Condition |
| :--- | :--- | :--- |
| **AC-01** | `FR-001` | Valid YAML/env config boots cleanly; negative/zero timeouts, port, memory limit, or concurrency caps fail fast with `RuntimeConfigError`. |
| **AC-02** | `FR-002`, `FR-003`, `FR-004` | `/health` returns `200` when alive (`503` on liveness fault); `/ready` returns `503` during `starting`/`draining`/`unhealthy` and `200` only when `ready`. |
| **AC-03** | `FR-005`, `NFR-002` | Valid tasks return `200` with `ServiceResponse` status; timeouts return `504`; concurrency overflow returns `503` without crashing. |
| **AC-04** | `FR-007`, `NFR-004` | `SIGTERM` flips `/ready` to `503`, lets in-flight tasks finish within `shutdown_grace_seconds`, and exits with code `0` (`graceful_exit=True`). |
| **AC-05** | `NFR-001`, `NFR-003` | Startup completes in `< 1.0 s`, P95 task execution `< 100 ms` locally, and container memory cap is enforced (`<= 256 MB`). |
| **AC-06** | Recovery & Replacement | Failed instance recovers on restart, and stateless task replacement routes subsequent requests to a healthy standby instance. |
