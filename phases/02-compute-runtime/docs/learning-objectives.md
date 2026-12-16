# Learning Objectives — Compute and Runtime

> **Phase:** `02-compute-runtime`

| ID | Learning Concept | Practical Phase 02 Work | Verification Artifact |
| :--- | :--- | :--- | :--- |
| **LO-01** | Process & container lifecycle (`starting → ready → draining → stopped`) | State machine inside `RuntimeLifecycle` managing transitions and probe responses | `src/application/lifecycle.py`, `tests/unit/test_lifecycle.py` |
| **LO-02** | Configuration management & fail-fast startup | `RuntimeSettings` validating positive timeouts, port, memory ceiling, and concurrency limits on boot | `src/config/settings.py`, `tests/negative/test_invalid_config.py` |
| **LO-03** | Liveness (`/health`) vs. Readiness (`/ready`) semantics | `/health` detects process corruption; `/ready` gates traffic during startup, drain, or overload | `src/application/router.py`, `tests/integration/test_probes.py` |
| **LO-04** | Resource limits & concurrency backpressure | Bounded semaphore + RSS memory check protecting an 8 GB Mac / Fargate container | `src/handlers/task_runner.py`, `tests/edge-case/test_resource_limits.py` |
| **LO-05** | Horizontal scaling & task replacement | Stateless multi-worker / replacement task routing simulation | `tests/failover/test_task_replacement.py` |
| **LO-06** | Graceful shutdown (`SIGTERM` / `SIGINT`) & draining | Signal handler flipping readiness to `503` and draining active tasks before exit | `src/handlers/shutdown.py`, `tests/recovery/test_graceful_shutdown.py` |
