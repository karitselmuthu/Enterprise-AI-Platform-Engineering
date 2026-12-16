# Edge Cases — Compute and Runtime

> **Question answered:** What unexpected situations can occur?

- **Burst concurrency above `max_concurrent_tasks`:** Handled by non-blocking `BoundedSemaphore`, returning `503 CONCURRENCY_LIMIT_EXCEEDED` cleanly without queuing unbounded memory (`tests/edge-case/test_resource_limits.py`).
- **Process RSS exceeding `memory_limit_mb` (256 MB):** Checked before admitting work, returning `503 MEMORY_LIMIT_EXCEEDED` before kernel OOM kill (`exit 137`).
- **Requests arriving before startup finishes (`starting` state):** `/health` returns `200`, `/ready` returns `503`, `/tasks/execute` returns `503 RUNTIME_NOT_READY`.
- **Requests arriving during `SIGTERM` drain:** `/ready` immediately drops to `503`, new tasks get `503`, while active in-flight tasks complete before clean exit.
