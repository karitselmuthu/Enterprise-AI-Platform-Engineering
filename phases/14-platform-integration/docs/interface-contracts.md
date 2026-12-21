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

### Phase 04 — `04-state-agent-memory`
- **State CRUD endpoints:** `PUT /state/{tenant_id}/{state_key}` (optimistic lock via `expected_version`; returns `version`, `expires_at`), `GET /state/{tenant_id}/{state_key}`, `DELETE /state/{tenant_id}/{state_key}`.
- **Memory & retention endpoints:** `PUT /memory/{tenant_id}/{session_id}`, `GET /memory/{tenant_id}/{session_id}` (filters by `memory_type`), `DELETE /memory/{tenant_id}/{session_id}`, `POST /retention/sweep`.
- **Isolation & error contracts:** Optional `X-Tenant-ID` mismatch -> `403 TENANT_ISOLATION_VIOLATION`; stale `expected_version` -> `409 VERSION_CONFLICT`; expired/missing -> `404 RECORD_NOT_FOUND`; sensitive memory keys redacted to `[REDACTED]`; outage -> `503 STORAGE_UNAVAILABLE`.

### Phase 05 — `05-messaging-events`
- **Publish & consume endpoints:** `POST /messages/publish` (`PublishMessageRequest` with `idempotency_key`, optional `duplicate_count`, `delay_seconds`; returns `202`), `POST /messages/consume` (`ConsumeRequest`; returns `ConsumeBatchResult`), `POST /queue/expire-visibility`, `GET /dlq`, `POST /dlq/replay`.
- **Delivery & idempotency contract:** At-least-once broker delivery (`visibility_timeout_seconds`, bounded `max_receive_count = 3` -> DLQ redrive) paired with consumer `IdempotencyLedger` guaranteeing at-most-once business outcomes per `(tenant_id, idempotency_key)`. Broker outage -> `503 BROKER_UNAVAILABLE`; queue full -> `503 QUEUE_CAPACITY_EXCEEDED`.

### Phase 06 — `06-caching-performance`
- **Cache-aside endpoints:** `POST /workload/read` (`ReadWorkloadRequest`: `tenant_id`, `namespace`, `resource_key`, `use_cache`, optional `ttl_seconds`), `PUT /workload/origin` (increments `origin_version` and auto-invalidates cache unless `skip_invalidation=true`), `POST /cache/invalidate` (single key or `all_for_tenant=true`), `POST /cache/toggle` (outage simulation), `GET /metrics`.
- **Correctness, stampede & outage contract:** Keys isolate tenants via `{tenant_id}:{namespace}:{resource_key}`; cold misses serialize under per-key single-flight locks; expired (`expires_at <= now`) or invalidated keys refresh transparently from origin (`origin_reader` hook or `DeterministicWorkload`); outage fail-open serves origin (`cache_fallback=true`) while fail-closed (`CACHE_FAIL_OPEN=false`) returns `503 CACHE_UNAVAILABLE`; TTL > `max_ttl_seconds` -> `422 TTL_LIMIT_EXCEEDED`.

### Phase 07 — `07-data-ingestion-rag`
- **Ingestion & recovery endpoints:** `POST /documents/ingest` (`IngestDocumentRequest` with `tenant_id`, `doc_id`, `title`, `content_type`, `content`, `classification`, `simulate_corrupt`), `POST /documents/reindex` (`ReindexRequest` replays raw S3 objects after outage).
- **Grounded retrieval & no-answer contract:** `POST /rag/retrieve` (`RetrieveQueryRequest`: `tenant_id`, `query`, `top_k`, `min_similarity`, `allowed_classifications`) returns `RetrieveQueryResponse` (`answered`, `no_answer_reason="NO_RELEVANT_CHUNKS"` when empty, formatted `context_text`, `hits`, `citations` with `doc_id`, `doc_version`, `chunk_id`, `source_uri`, `score`). Version updates evict stale chunks atomically; dependency outages return `503 EMBEDDING_UNAVAILABLE` / `INDEX_UNAVAILABLE`; validation failures return `413`/`415`/`422`.

### Phase 08 — `08-model-inference-routing`
- **Completion & catalog endpoints:** `POST /inference/complete` (`InferenceRequest`: `tenant_id`, `task_class`, `prompt`, optional `preferred_model`, `max_tokens`, `allow_fallback`, `context_chunks`, `citations`, `rag_answered`), `GET /models`, `POST /providers/toggle`, `GET /metrics`.
- **Fallback, budget & RAG abstention contract:** Routes per `routing-policy.yaml`, transitioning across approved fallbacks on `429/502/503/504`/`MAX_TOKENS_EXCEEDED` when `allow_fallback=true`; tracks `usage` (`prompt_tokens`, `completion_tokens`, `total_tokens`, `estimated_cost_usd`); blocks exhausted tenant caps (`402 BUDGET_EXHAUSTED`); abstains at zero token spend (`abstained=true`, `INSUFFICIENT_RAG_CONTEXT`) when `rag_answered=false`.

### Phase 09 — `09-agent-runtime-tools`
- **Agent run & tool endpoints:** `POST /agent/runs` (`StartAgentRunRequest`), `GET /agent/runs/{run_id}`, `POST /agent/runs/{run_id}/approve` (`ApprovalDecisionRequest`), `POST /agent/runs/{run_id}/interrupt`, `POST /agent/runs/{run_id}/resume`, `GET /tools`, `POST /planner/toggle`, `GET /metrics`.
- **Execution bounds & approval contract:** Enforces `max_steps`, `max_tool_calls`, `max_duplicate_tool_calls` (`STOPPED_LOOP_LIMIT`), strict Pydantic tool argument validation (`UNKNOWN_TOOL` / `INVALID_TOOL_ARGS`), `tool_timeout_seconds` + bounded retry (`TOOL_TIMEOUT` / `MALFORMED_TOOL_OUTPUT`), consequential `requires_approval=true` pause (`AWAITING_APPROVAL`), and pluggable `planner_fn` propagating planner `503` outages cleanly.

### Phase 10 — `10-security-governance`
- **Security, guardrail & secret endpoints:** `POST /policies/evaluate` (`PolicyEvaluateRequest`), `POST /guardrails/input` (`InputGuardrailRequest`), `POST /guardrails/output` (`OutputGuardrailRequest`), `POST /secrets/read` (`SecretAccessRequest`), `GET /audit/logs`, `POST /admin/toggle-outage` (`ToggleOutageRequest`).
- **RBAC, redaction & fail-closed contract:** Evaluates identity (`MISSING_IDENTITY`), role allowlists for tools (`TOOL_NOT_PERMITTED`) and classifications (`CLASSIFICATION_DENIED`), prompt bounds and injection rules (`INPUT_TOO_LARGE` / `PROMPT_INJECTION_DETECTED`), output PII & secret marker redaction (`email`, `ssn`, `phone`, `secret_token`), secret prefix scoping (`403 SECRET_ACCESS_DENIED`), and fail-closed HTTP `503` outages (`POLICY_ENGINE_UNAVAILABLE` / `SECRETS_BACKEND_UNAVAILABLE`) with zero-secret sanitized audit logs.

## Planned Contracts (Updated Upon Phase Completion)
- **Phases 11–13:** Observability/trace export, DR failover, and FinOps token/cost attribution records.
