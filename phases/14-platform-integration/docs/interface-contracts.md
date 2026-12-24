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

### Phase 11 — `11-observability-agentops`
- **Telemetry & evaluation endpoints:** `POST /telemetry/traces` (`TraceEventRequest`), `GET /telemetry/traces`, `POST /telemetry/exporter/toggle` (`ExporterToggleRequest`), `POST /prompts/register`, `POST /evaluations/run` (`EvaluationRequest`), `GET /metrics`.
- **Correlation, redaction & LLMOps contract:** Scrubs credential keys (`authorization`, `token`, `secret`) and regex PII/API keys before trace persistence; buffers up to `buffer_max_events` during exporter outages and flushes FIFO upon recovery; rejects unknown prompt versions (`400 UNKNOWN_PROMPT_VERSION`) and flags scores below `min_eval_score` (`regression_detected=true`).

### Phase 12 — `12-reliability-disaster-recovery`
- **Reliability & DR endpoints:** `GET /dr/status`, `POST /dr/snapshots`, `POST /dr/probe`, `POST /dr/snapshots/corrupt`, `POST /dr/recover` (`RecoverRequest`).
- **Failover & verified recovery contract:** Fails over `primary -> secondary` after `failover_threshold` consecutive failed probes (`503 ALL_REGIONS_UNAVAILABLE` if both fail); rejects corrupted backups via SHA-256 verification (`422 CHECKSUM_MISMATCH`); verifies restored state within `rto_seconds` (`5.0s`) and `rpo_seconds` (`1.0s`).

### Phase 13 — `13-finops`
- **FinOps endpoints:** `POST /finops/usage` (`CostRecordRequest`), `GET /finops/records`, `POST /finops/budgets`, `GET /finops/budgets/{tenant_id}`, `GET /finops/summary`, `POST /finops/admin/toggle-outage`.
- **Attribution & budget threshold contract:** Enforces `tenant_id`, `workload`, `environment` allocation tags (`422 MISSING_COST_TAGS`); computes deterministic token + compute USD unit cost (`400 UNKNOWN_MODEL_RATE` on unpriced models); evaluates `OK`, `WARNING (>= 80%)`, and `EXCEEDED (> 100%)` with model optimization advice.

### Phase 14 — `14-platform-integration` (`Gate E`)
- **Platform integration endpoints (`:8014`):** `POST /platform/execute` (`PlatformExecuteRequest`), `GET /platform/status` (`PlatformStatusResponse`), `POST /platform/faults/toggle` (`TogglePlatformFaultRequest`).
- **End-to-end Gate E contract:** Composes Phases `01`–`13` in-process via `PlatformRuntime`, preserving `X-Correlation-Id`, enforcing fail-closed ingress (`01`) and guardrails (`10`) on user inputs and retrieved Phase 07 documents (`guardrails.input.document_*`) before workflow/data (`03/02 -> 04/05/06`) and model inference (`08 -> 09`), sanitizing egress, attributing FinOps spend (`13`), and recording DR snapshots (`12`) + measured step-level telemetry/evals (`11`).

### Phase 15 — `15-ai-sdlc-integration` (`Gate F`)
- **AI SDLC & Candidate endpoints (`:8015`):**
  - Candidate flow: `POST /sdlc/candidates/submit` (`CandidateSubmissionRequest`, `extra="forbid"`), `GET /sdlc/candidates/{candidate_id}`, `POST /sdlc/candidates/promote` (`PromoteCandidateRequest`), `POST /sdlc/candidates/rollback` (`RollbackRequest`).
  - Closed-loop workflow: `POST /sdlc/triage/run`, `POST /sdlc/pipeline/execute`, `POST /sdlc/sre/incident-review`, `GET /sdlc/status`, `POST /sdlc/faults/toggle`.
- **Gate F contract (Platform-Measured Golden Evals):** Enforces strict run states (`submitted -> building -> evaluating -> approved/rejected -> promoted -> rolled_back | failed`), immutable SHA-256 artifact manifests (`S3`/mock), platform-measured golden set evaluation (`eval_score >= 0.70`, `groundedness >= 0.75`, `latency_ms <= 350.0`, critical-case & regression gates), automatic/manual rollback on promotion failures, plus deterministic `ordering.py` Work Intake -> `sre` loop across `01`–`14`. CI golden runs execute against mock inference & hash embeddings (`PRR-05`).

### Phase 16 — `16-e2e-failure-resilience`
- **Resilience workflow endpoints (`:8016`):** `GET /resilience/scenarios`, `POST /resilience/execute` (`ResilienceExecuteRequest` carrying Phase 15 candidate fields + test-only `fault_scenario`), `GET /resilience/executions/{execution_id}`, `POST /resilience/executions/{execution_id}/resume` (`ResumeExecutionRequest`), `POST /resilience/ai-cascade`, `POST /resilience/faults/toggle`, `GET /resilience/status`.
- **E2E resilience contract:** Connects API Gateway (`AWS_IAM` in sandbox) -> Lambda idempotency/fault guard -> Step Functions Standard ASL (`workflows/resilience-workflow.asl.json` with `Retry` `MaxAttempts=2` + `Catch` compensation) -> DynamoDB conditional state/checkpoint + S3 KMS artifact + CloudWatch Logs, plus Route 53 failover & AWS FIS drills. Production triage defaults to Bedrock Claude (`global.anthropic.claude-sonnet-4-6`, synthetic data only) with code-enforced ordering; Ollama is optional for local development only.

### Phase 17 — `17-production-readiness-review`
- **Enterprise PRR endpoints (`:8017`):** `GET /prr/inventory`, `POST /prr/evaluate` (`PRREvaluateRequest`), `POST /prr/signoff` (`PRRSignoffRequest`), `GET /prr/risks`, `POST /prr/risks/{risk_id}/waive`, `POST /prr/faults/toggle`, `GET /prr/audit/logs`.
- **PRR contract:** Scans Phases `01–16` artifacts read-only, evaluates 5 governance pillars, enforces `PRR-01..05` production blockers (`409 SIGNOFF_BLOCKED` while open; `APPROVED` once all blockers are closed/waived even with `require_multi_region_dr=true`), and publishes KMS-encrypted CloudWatch audit logs + `ReadinessBlockedCount` metrics under a `USD 15` budget cap.

## Active Integration Milestone
All core platform layers (**Phases 01–13**), Level-2 boundaries (**B-01..B-12**, **Gates A–D**), **Gate E** (`Phase 14`), **Gate F** (`Phase 15`), **E2E Failure & Resilience** (`Phase 16`), and **Enterprise PRR** (`Phase 17`) are completed and verified within sandbox/local bounds (`CONDITIONAL_APPROVAL` for sandbox; `PRR-01` tracked for multi-region production).
