# Development Sequence — Compute and Runtime

> **Phase:** `02-compute-runtime`

1. `src/config/settings.py` (Configuration & fail-fast invariants)
2. `src/application/models.py` (Task, probe, and status schemas)
3. `src/handlers/telemetry.py` (Structured JSON logs & process RSS measurement)
4. `src/application/lifecycle.py` (State machine & in-flight task tracking)
5. `src/handlers/task_runner.py` (Concurrency semaphore, timeout, fault hooks, `reference-app`)
6. `src/handlers/shutdown.py` (`SIGTERM` / `SIGINT` graceful draining)
7. `src/application/router.py` (`/`, `/health`, `/ready`, `/runtime/status`, `/tasks/execute`)
8. `src/application/main.py` (`create_app()`, FastAPI lifespan startup/shutdown wiring)
