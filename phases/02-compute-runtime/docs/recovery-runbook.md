# Recovery Runbook — Compute and Runtime

> **Question answered:** How do we restore normal operations?

1. **Invalid Configuration Crash (`RuntimeConfigError`):**
   - Inspect startup error message, correct `RUNTIME_*` env var or `config/runtime-targets.yaml`, and restart process/container.
2. **Unhealthy Liveness Probe (`/health -> 503`):**
   - Orchestrator (Docker/ECS) terminates unhealthy task and launches a replacement container; verify `/ready -> 200` on replacement instance.
3. **Graceful Drain / Deployment Replacement (`SIGTERM`):**
   - Runtime rejects new work (`503`), finishes active tasks within `shutdown_grace_seconds`, and exits `0` while replacement task serves traffic.
4. **Resource Saturation (`503 CONCURRENCY_LIMIT_EXCEEDED` / `MEMORY_LIMIT_EXCEEDED`):**
   - Scale task count horizontally or increase `max_concurrent_tasks` / `memory_limit_mb` within host/Fargate limits.
