# Scope and Exclusions — Compute and Runtime

> **Phase:** `02-compute-runtime`

## 1. In-Scope Capabilities

1. **Validated Runtime Configuration:** Fail-fast startup loading from `config/runtime-targets.yaml` and environment variables (`RUNTIME_*`).
2. **Task Execution Workload:** HTTP task worker (`POST /tasks/execute`) backed by `reference-app` with configurable concurrency limits (`max_concurrent_tasks`), simulated task latency, and deterministic error handling.
3. **Lifecycle & Health Probes:**
   - `GET /health`: Process liveness probe (reports `503` if fatal runtime fault injected).
   - `GET /ready`: Readiness probe (returns `200` only when initialized, not draining, and within concurrency/dependency health bounds; returns `503` during startup, drain, or fault).
   - `GET /runtime/status`: Operational snapshot (PID, uptime, state, active tasks, processed count, memory RSS MB).
4. **Graceful Shutdown & Draining:** Handle `SIGTERM`/`SIGINT` by flipping state to `draining` (`/ready -> 503`), waiting for in-flight tasks up to `shutdown_grace_seconds`, and exiting cleanly.
5. **Container Packaging & ECS/Fargate Alignment:** Multi-stage/slim `Dockerfile`, `docker-compose.yaml` (`256m` memory cap, `0.5` CPU, Docker healthcheck), Terraform ECS/ECR/CloudWatch definitions, and LocalStack config (`ecs,ecr,logs`).

## 2. Out-of-Scope / Excluded Capabilities

| Excluded Capability | Owning Phase | Reason |
| :--- | :--- | :--- |
| JWT authentication, RBAC, external API rate limits | Phase 01 (`01-api-gateway-ingress`) | Already handled at the ingress edge |
| Multi-step durable workflows, checkpoints, pause/resume | Phase 03 (`03-workflow-orchestration`) | Phase 02 executes single bounded tasks |
| Persistent database state & agent memory | Phase 04 (`04-state-agent-memory`) | Runtime tasks remain stateless |
| Async SQS/SNS queues & idempotency | Phase 05 (`05-messaging-events`) | Task requests are synchronous HTTP/process calls |
| Multi-region failover & chaos orchestration | Phase 12 & Phase 16 | Phase 02 validates single-service container restart and task replacement |
