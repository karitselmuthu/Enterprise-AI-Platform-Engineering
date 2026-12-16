# Non-Functional Requirements — Compute and Runtime

> **Phase:** `02-compute-runtime`

| ID | Category | Target | Measurement Method |
| :--- | :--- | :--- | :--- |
| **NFR-001** | Startup Time | Application initializes and reaches `ready` in `< 1000 ms` | Measured in `tests/integration/test_lifecycle_api.py` and `execution-results.md` |
| **NFR-002** | Task Latency | P95 local task execution `< 100 ms` (excluding injected delay) | Measured in `tests/integration/test_lifecycle_api.py` |
| **NFR-003** | Resource Bounds | Container memory capped at `256 MB`, CPU at `0.5 vCPU`, `max_concurrent_tasks = 8` | `config/runtime-targets.yaml`, `docker-compose.yaml`, `tests/edge-case/test_resource_limits.py` |
| **NFR-004** | Availability & Draining | Zero dropped in-flight tasks during `SIGTERM` within `shutdown_grace_seconds` (`5.0 s`) | `tests/recovery/test_graceful_shutdown.py` (live subprocess `SIGTERM` + in-process drain tests) |
| **NFR-005** | Recoverability | Process restart or replacement task reaches `ready` within `< 2.0 s` | `tests/recovery/` and `tests/failover/test_task_replacement.py` |
| **NFR-006** | Observability | 100% of lifecycle transitions and task executions emit structured JSON logs | `tests/unit/test_telemetry.py` |
