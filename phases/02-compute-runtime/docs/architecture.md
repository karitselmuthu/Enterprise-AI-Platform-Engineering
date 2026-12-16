# Architecture — Compute and Runtime

> **Question answered:** How does this layer work?

## Local Runtime Architecture

![Phase 02 Local Compute and Runtime Architecture](diagrams/local-runtime.svg)

*Interactive source: [local-runtime.html](diagrams/local-runtime.html)*

## AWS ECS Fargate Target Architecture

![Phase 02 AWS ECS Fargate Runtime Architecture](diagrams/aws-ecs-runtime.svg)

*Interactive source: [aws-ecs-runtime.html](diagrams/aws-ecs-runtime.html)*

## Component Summary

1. **`RuntimeSettings` (`src/config/settings.py`):** Loads `config/runtime-targets.yaml` + `RUNTIME_*` env overrides and validates invariants before accepting traffic.
2. **`RuntimeLifecycle` (`src/application/lifecycle.py`):** Thread-safe state machine (`starting → ready → draining → stopped` / `unhealthy`) backing `/health` and `/ready`.
3. **`TaskRunner` (`src/handlers/task_runner.py`):** Executes enterprise service requests via `reference_app.handle_service_request` under bounded concurrency (`Semaphore`) and timeout enforcement.
4. **`ShutdownController` (`src/handlers/shutdown.py`):** Traps `SIGTERM`/`SIGINT`, switches readiness to `503`, drains active tasks up to `shutdown_grace_seconds`, and logs clean exit.
5. **`RuntimeTelemetry` (`src/handlers/telemetry.py`):** Emits structured JSON lifecycle and task execution logs and tracks RSS memory / counters.
