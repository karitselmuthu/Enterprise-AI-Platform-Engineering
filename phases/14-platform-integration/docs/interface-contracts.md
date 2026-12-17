# Cross-Phase Interface Contracts

Each completed phase registers its exposed request, response, error, and header contracts here so downstream phases and boundary tests (`tests/boundary/` and Phase 14) validate against explicit agreements.

## Built Phases

### Phase 01 — `01-api-gateway-ingress`
- **Ingress endpoints:** `POST /api/v1/requests` (`202` accepted), `POST /api/v1/requests/validate` (`200`), `GET /health` (`200`), `GET /ready` (`200`/`503`), `GET /metrics` (`200` admin).
- **Agreed headers & claims:** `Authorization: Bearer <jwt>` (HS256, `tenant_id`, `role`, `scopes`), optional `X-Correlation-ID` (auto-generated UUID if absent, always echoed in response header & body `correlation_id`).
- **Gateway error contract:** Unauthorized -> `401 UNAUTHORIZED` / `TOKEN_EXPIRED`; Denied role/tenant -> `403 FORBIDDEN`; Schema error -> `422`; Downstream unavailable -> `503`; Downstream timeout -> `504`. Rejected requests never invoke downstream backends.

### Phase 02 — `02-compute-runtime`
- **Execution endpoint:** `POST /tasks/execute` (`TaskRequest`: `task_id`, `tenant_id`, `actor_id`, `category`, `payload`, `simulated_duration_seconds`).
- **Probe endpoints:** `GET /health` (`200`/`503`), `GET /ready` (`200` when `ready`; `503` while `starting`, `draining`, or `stopped`), `POST /runtime/drain`, `GET /runtime/status`.
- **Error mapping:** Timeout (`> task_timeout_seconds`) -> `504 TASK_TIMEOUT` (concurrency slot always released); Drained/unready -> `503 RUNTIME_NOT_READY`; Capacity exhausted -> `503 CONCURRENCY_LIMIT_EXCEEDED`.

### Phase 03 — `03-workflow-orchestration`
- **Workflow endpoints:** `POST /executions` (`StartExecutionRequest` with optional `idempotency_key`, `pause_after_step`), `POST /executions/{id}/resume`, `POST /executions/{id}/interrupt`, `POST /executions/{id}/cancel`, `GET /executions/{id}`.
- **Ordered states & outcomes:** `receive -> validate -> process -> verify -> complete` -> `SUCCEEDED`, `PAUSED`, `INTERRUPTED`, `FAILED`, `TIMED_OUT`, `CANCELLED`.
- **Downstream task delegation (`process` step):** Calls compute execution (`process_executor`), mapping downstream `503` -> `TransientTaskError` (retried up to `max_retries`), `504` -> `StepTimeoutError` (`TIMED_OUT`), and `4xx` -> `PermanentTaskError` (`FAILED`, zero retries).

## Planned Contracts (Updated Upon Phase Completion)
- **Phase 04 (`04-state-agent-memory`):** Checkpoint save/load contract + agent memory retention/privacy schema.
- **Phase 05 (`05-messaging-events`):** Idempotent event envelope + consumer ack/DLQ contract.
- **Phase 06 (`06-caching-performance`):** Cache lookup, TTL, and write-invalidation contract.
- **Phases 07–13:** RAG context/citation schema, Model inference & fallback envelope, Agent tool authorization & guardrail hooks, Observability/trace export, DR failover, and FinOps token/cost attribution records.
