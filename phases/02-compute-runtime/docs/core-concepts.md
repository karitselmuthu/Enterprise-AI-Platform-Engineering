# Core Concepts — Compute and Runtime

> **Phase:** `02-compute-runtime`

## 1. Liveness vs. Readiness Probes

- **Liveness (`GET /health`):** Answers *"Should the orchestrator kill and restart this container?"* It stays `200` even while draining or temporarily busy, returning `503` only on unrecoverable internal corruption.
- **Readiness (`GET /ready`):** Answers *"Should the load balancer send new requests to this instance?"* It returns `503` during startup initialization, `SIGTERM` draining, or when downstream/resource health fails.

## 2. Graceful Shutdown Sequence (`SIGTERM`)

When ECS Fargate or Docker stops a container:
1. Orchestrator sends `SIGTERM` and removes the task from target-group rotation.
2. Runtime transitions state from `ready` → `draining`, so `/ready` immediately returns `503` and new `/tasks/execute` calls are rejected with `503` (`TASK_DRAINING`).
3. Runtime awaits completion of currently executing tasks up to `shutdown_grace_seconds`.
4. Once `in_flight == 0` (or grace period expires), the process flushes logs and exits cleanly (`0`).

## 3. Bounded Concurrency & Backpressure

Without a concurrency bound (`max_concurrent_tasks`), a traffic spike queues unbounded coroutines/threads until container memory hits `256 MB` and the kernel OOM-kills (`exit 137`) the process. A non-blocking semaphore cap rejects excess work immediately (`503 SERVER_BUSY`), keeping active tasks healthy.
