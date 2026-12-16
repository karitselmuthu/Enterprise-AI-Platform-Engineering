# Functional Requirements — Compute and Runtime

> **Phase:** `02-compute-runtime`

| ID | Requirement | Acceptance Condition | Implementing Module |
| :--- | :--- | :--- | :--- |
| **FR-001** | Start cleanly from validated configuration | Load `config/runtime-targets.yaml` and `RUNTIME_*` env vars; raise `RuntimeConfigError` and refuse startup on invalid values. | `src/config/settings.py` |
| **FR-002** | Maintain explicit runtime lifecycle state | Track `starting`, `ready`, `draining`, `unhealthy`, and `stopped` transitions safely across concurrent threads/coroutines. | `src/application/lifecycle.py` |
| **FR-003** | Report process liveness (`GET /health`) | Return `200` when alive, or `503` when an unrecoverable liveness fault is active. | `src/application/router.py` |
| **FR-004** | Report traffic readiness (`GET /ready`) | Return `200` only when state is `ready`; return `503` while `starting`, `draining`, `unhealthy`, or `stopped`. | `src/application/router.py` |
| **FR-005** | Process enterprise service-request tasks (`POST /tasks/execute`) | Validate task payload (`ServiceRequest`), enforce `max_concurrent_tasks` and `task_timeout_seconds`, invoke `reference-app`, and return standardized `TaskResult`. | `src/handlers/task_runner.py`, `src/application/models.py` |
| **FR-006** | Expose runtime diagnostics (`GET /runtime/status`) | Return task ID/instance ID, lifecycle state, uptime, `in_flight_tasks`, `completed_tasks`, `rejected_tasks`, and current RSS memory MB. | `src/application/router.py` |
| **FR-007** | Respond gracefully to shutdown signals (`SIGTERM`/`SIGINT`) | Transition immediately to `draining`, reject new tasks (`503`), wait for active tasks up to `shutdown_grace_seconds`, and record clean shutdown state. | `src/handlers/shutdown.py`, `src/application/main.py` |
| **FR-008** | Emit structured JSON lifecycle logs | Log startup, readiness changes, task execution/rejection, and shutdown draining with correlation/task IDs. | `src/handlers/telemetry.py` |
