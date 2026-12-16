# Failure Scenarios — Compute and Runtime

> **Phase:** `02-compute-runtime`

| Scenario ID | Failure Condition | Expected Runtime Behavior | Automated Test |
| :--- | :--- | :--- | :--- |
| `RT-FI-01` | Invalid startup configuration | Refuse startup with `RuntimeConfigError` | `tests/negative/test_invalid_config.py` |
| `RT-FI-02` | Process still initializing (`starting`) | `/health=200`, `/ready=503`, tasks rejected (`503`) | `tests/integration/test_lifecycle_api.py` |
| `RT-FI-03` | Fatal liveness fault (`unhealthy`) | `/health=503`, `/ready=503`, tasks rejected (`503`) | `tests/failure-injection/test_runtime_failures.py` |
| `RT-FI-04` | Concurrency cap exceeded | Excess requests return `503 CONCURRENCY_LIMIT_EXCEEDED` | `tests/edge-case/test_resource_limits.py` |
| `RT-FI-05` | Memory cap (`256 MB`) exceeded | Requests rejected (`503 MEMORY_LIMIT_EXCEEDED`) before OOM | `tests/edge-case/test_resource_limits.py` |
| `RT-FI-06` | Task exceeds `task_timeout_seconds` | Returns `504 TASK_TIMEOUT` and decrements `in_flight` | `tests/failure-injection/test_runtime_failures.py` |
| `RT-FI-07` | Process termination (`SIGTERM`) during task | `/ready=503`, in-flight task finishes cleanly, process exits `0` | `tests/recovery/test_graceful_shutdown.py` |
