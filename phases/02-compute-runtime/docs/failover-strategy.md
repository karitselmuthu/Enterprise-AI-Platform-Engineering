# Failover Strategy — Compute and Runtime

> **Question answered:** What happens when a dependency fails?

1. **Container / Process Liveness Failure:** `/health` switches to `503`, signaling Docker/ECS to terminate the unhealthy task and replace it with a healthy standby instance (`tests/failover/test_task_replacement.py`).
2. **Task Timeout:** Tasks exceeding `task_timeout_seconds` fail deterministically with `504 TASK_TIMEOUT` and release concurrency slots (`in_flight` returns to `0`).
3. **Graceful Drain on Replacement / Scale-In:** `SIGTERM` removes the instance from readiness (`/ready -> 503`) so traffic shifts to healthy instances while in-flight work finishes cleanly.
