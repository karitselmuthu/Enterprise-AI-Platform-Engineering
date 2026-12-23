# Local Testing Guide — Phase 16 (`16-e2e-failure-resilience`)

> **Fault Isolation Rule:** Controlled fault scenarios and AI cascade fault simulations are gated by `ALLOW_FAULT_INJECTION=true` (test/sandbox configs only). In production (`PLATFORM_ENV=prod`) or default runs (`ALLOW_FAULT_INJECTION=false`), any non-`"none"` fault returns `403 FAULT_INJECTION_DISABLED`.

## 1. Safe Swagger & Endpoint Execution Order (`:8016`)

1. `GET /health` — Read-only liveness probe (`{"status": "healthy", "phase": "16-e2e-failure-resilience"}`).
2. `GET /ready` — Read-only readiness probe verifying loaded ASL state count (`asl_states`).
3. `GET /resilience/scenarios` — Read-only catalog of all six controlled failure scenarios, triggers, expected states, and collected evidence fields.
4. `POST /resilience/execute` — **(IDEMPOTENT, SIDE-EFFECTING)** Runs API Gateway -> Lambda Idempotency Guard -> Step Functions Retry/Catch -> DynamoDB/S3 + CloudWatch Logs.
   - Re-sending an identical `idempotency_key` + payload returns `"idempotent_replay": true` (`side_effect_count: 1`).
   - Re-sending an existing `idempotency_key` with a different payload returns `409 IDEMPOTENCY_CONFLICT`.
5. `GET /resilience/executions/{execution_id}` — Inspects persisted state, `attempt_history`, `checkpoint`, `s3_uri`, and `step_transitions`.
6. `POST /resilience/executions/{execution_id}/resume` — **(STATE-MUTATING RECOVERY)** Resumes an `INTERRUPTED` or `ARTIFACT_STORAGE_FAILURE` run from its DynamoDB checkpoint without re-running `ExecutePipelineTask`.
7. `POST /resilience/ai-cascade` — Runs SDLC triage evaluation (`bedrock` default via `INF_BEDROCK_REASONING_PRO_ID`, or optional `claude` / local `ollama`; `mode="mock"` or `"live"`) through raw invariant checks + deterministic enforcement (`enforce_triage_rules`), optional fallback routing, and downstream resilience workflow execution. (**Use synthetic data only** when `global.*` Bedrock profiles such as `global.anthropic.claude-sonnet-4-6` are active.)
8. `POST /resilience/faults/toggle` — **(STATE-MUTATING FAULT INJECTION)** Toggles adapter faults (`"s3"`, `"dynamodb"`, `"task_transient"`, `"access_denied"`). Reset `fault_active: false` afterward.
9. `GET /resilience/status` — Read-only active fault flags, execution/artifact counts, and redacted log events.

## 2. Input Parameters & Constraints

### `ResilienceExecuteRequest` (`POST /resilience/execute`)

| Field | Type | Constraints / Values |
| :--- | :--- | :--- |
| `candidate_id`, `prompt_version`, `model_version` | `string` (required) | Length `1..64` (Phase 15 contract) |
| `idempotency_key` | `string` (required) | Length `1..128` — atomic DynamoDB claim |
| `artifact_payload` | `object` | Default `{}` — hashed for SHA-256 drift detection |
| `caller_role` | `string` | Default `"release-operator"`; `"unauthorized-caller"` fails closed with `ACCESS_DENIED` |
| `fault_scenario` | enum | `"none"`, `"transient_task_error"`, `"exhausted_retries"`, `"duplicate_request"`, `"interrupted_execution"`, `"artifact_storage_failure"`, `"denied_access"` |
| `fault_config` | `object \| null` | Optional `fail_attempts` (`0..5`), `fault_source` (`"test-config" \| "synthetic-fixture"`) |

### `AiCascadeRequest` (`POST /resilience/ai-cascade`)

| Field | Type | Constraints / Values |
| :--- | :--- | :--- |
| `case_id` | `string` (required) | e.g. `"triage-prioritize-clear"`, `"triage-prioritize-vague"` |
| `provider`, `fallback_provider` | enum | `"bedrock"` (default) \| `"claude"` \| `"ollama"` (`fallback_provider` optional; Ollama is local-only) |
| `mode` | enum | `"mock" \| "live"` (invokes Bedrock Converse API, `claude -p`, or local Ollama endpoint) |
| `bedrock_model_id`, `aws_region` | `string \| null` | Defaults to `INF_BEDROCK_REASONING_PRO_ID` (`global.anthropic.claude-sonnet-4-6`) and `AWS_DEFAULT_REGION` (`ap-south-1`); synthetic data only on `global.*` |
| `ollama_model`, `ollama_endpoint` | `string` | Optional local fallback: `"llama3.2-sdlc:8k"`, `"http://127.0.0.1:11434"` |
| `timeout_seconds` | `float` | `0.2..120.0` (fallback gets `max(timeout_seconds, 45.0)`) |
| `simulate_provider_timeout`, `simulate_malformed_response` | `bool` | Test-config gated fault triggers |
| `downstream_fault` | `FaultScenario` | Propagated to `ResilienceWorkflowEngine.execute` when triage enforcement succeeds |

## 3. Exact Local & Test Commands

```bash
# Start local FastAPI server (faults enabled strictly for local test run)
ALLOW_FAULT_INJECTION=true ./phases/16-e2e-failure-resilience/scripts/run-local.sh

# Happy path (without ALLOW_FAULT_INJECTION=true, non-"none" faults return 403)
curl -sS -X POST http://127.0.0.1:8016/resilience/execute \
  -H "Content-Type: application/json" \
  -d @phases/16-e2e-failure-resilience/fixtures/valid/baseline-candidate.json | jq

# Run smoke test, full 9-category suite, and DevSecOps scan
./phases/16-e2e-failure-resilience/scripts/smoke-test.sh
./phases/16-e2e-failure-resilience/scripts/validate.sh
./scripts/devsecops-scan.sh --phase 16-e2e-failure-resilience
```
