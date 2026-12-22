# Local Testing Guide — Phase 15 (`15-ai-sdlc-integration` — Gate F)

## 1. Safe Swagger & Endpoint Execution Order (:8015)

1. `GET /health` — Read-only liveness check (`{"status": "healthy", "phase": "15-ai-sdlc-integration"}`).
2. `GET /ready` — Read-only readiness check verifying Phase `14` bridge mounted all `13` layers.
3. `POST /sdlc/triage/run` — Runs deterministic Work Intake (`import` SHA-256 hash -> fixed `readiness` -> code-owned `ordering.py` -> `scope`).
4. `POST /sdlc/pipeline/execute` — Runs complete closed-loop Gate F (`triage -> architect -> coder -> qa -> release -> sre`) across Phases `01`–`14`.
5. `POST /sdlc/sre/incident-review` — Emits an SRE incident event (`05`) and proves follow-up items missing acceptance criteria stay blocked at `Needs detail first`.
6. `GET /sdlc/status` — Read-only operational dashboard (eval toggle state, DR region, telemetry counters, FinOps summary).
7. `POST /sdlc/faults/toggle` — **(STATE-MUTATING FAULT INJECTION)** Simulates outages in `"08" | "10" | "11" | "12" | "13"` or QA evaluation regression (`"eval"`). Always reset `"fault_active": false` afterward.

## 2. Headers & Authentication Claims

- `POST /sdlc/triage/run`, `POST /sdlc/pipeline/execute`, and `POST /sdlc/sre/incident-review` echo `X-Correlation-Id` on every response.
- Internally, `SdlcOrchestrator` issues a Phase `01` JWT (`subject=actor_id`, `tenant_id`, `role`, `scopes=["requests:submit", "requests:validate"]`) and checks RBAC + untrusted backlog text via Phase `10` (`/policies/evaluate`).
- Set `"simulate_invalid_jwt": true` on `/sdlc/pipeline/execute` to test ingress rejection (`status="DENIED"`, `reason_code="INGRESS_UNAUTHORIZED"`).

## 3. Request Parameters, Types, Bounds & Enums

### `IssueInput`

| Field | Type | Default / Bounds | Constraints |
| :--- | :--- | :--- | :--- |
| `id` | `string` (required) | Length `1..32` | Unique issue identifier (e.g. `"SHOP-1"`) |
| `title` | `string` | `""` (`0..200`) | Issue summary |
| `description` | `string` | `""` (`0..4000`) | Problem narrative (`>= 15` chars for readiness) |
| `acceptance` | `string` | `""` (`0..2000`) | Testable criteria; vague words (`fast`, `robust`, `tbd`, etc.) fail readiness |
| `scope` | `string` | `""` (`0..500`) | Bounded change surface |
| `dependencies` | `list[string]` | `[]` | Prerequisite issue IDs |
| `requester` | `string` | `""` (`0..128`) | Product owner / requester name |
| `open_questions` | `list[string]` | `[]` | Non-empty open questions fail readiness |

### `SdlcExecuteRequest` (`POST /sdlc/pipeline/execute`)

| Field | Type | Default / Bounds | Allowed Values |
| :--- | :--- | :--- | :--- |
| `tenant_id`, `actor_id`, `role` | `string` | `"acme-fin"`, `"sdlc-lead-01"`, `"analyst"` | Length `1..64` / `1..32` |
| `release_target` | `string` | `"service-request-v1.5.0"` | Length `1..64` |
| `issues` | `list[IssueInput]` | Minimum `1` item | Validated backlog register |
| `proposed_rows` | `list[list[string]]` | `[]` | Optional `[Rank, Issue, Decision, Why, DependsOn, Questions]` draft |
| `sre_followups` | `list[dict]` | `[]` | Optional `--sre-review` incident follow-up actions |
| `approve_release` | `boolean` | `true` | `false` pauses at `AWAITING_APPROVAL` |
| `simulated_eval_score` | `float \| null` | `null` (`0.0..1.0`) | Optional override `< 0.70` triggers `QA_EVAL_REGRESSION_BLOCKED` |
| `simulate_invalid_jwt` | `boolean` | `false` | `true` triggers `INGRESS_UNAUTHORIZED` |
| `correlation_id` | `string \| null` | `null` (`<= 128`) | Auto-generated `corr-gate-f-<hex8>` if omitted |

### `ToggleSdlcFaultRequest` (`POST /sdlc/faults/toggle`)

| Field | Type | Enum | Side Effect |
| :--- | :--- | :--- | :--- |
| `target_phase` | `enum` | `"08" \| "10" \| "11" \| "12" \| "13" \| "eval"` | Composed layer or QA eval gate |
| `fault_active` | `boolean` | `true \| false` | Injects or recovers fault |

## 4. Fault Inputs & Environment Overrides (`SDLC_*`)

| Variable | Default (`config/sdlc-targets.yaml`) | Constraint |
| :--- | :--- | :--- |
| `SDLC_PORT` / `PLATFORM_PORT` | `8015` | Integer `1..65535` |
| `SDLC_MIN_EVAL_SCORE` | `0.70` | Float `0.0..1.0` |
| `SDLC_REQUIRE_RELEASE_APPROVAL` | `true` | `"true" \| "false"` |
| `SDLC_E2E_P95_MS` | `350.0` | Positive float |
| `SDLC_MEMORY_LIMIT_MB` / `SDLC_CPU_LIMIT` | `512` / `0.75` | Positive bounds |

## 5. Exact Execution & Validation Commands

```bash
# Start local FastAPI server (Swagger UI: http://127.0.0.1:8015/docs)
./phases/15-ai-sdlc-integration/scripts/run-local.sh

# Happy-path pipeline curl
curl -sS -X POST http://127.0.0.1:8015/sdlc/pipeline/execute \
  -H "Content-Type: application/json" \
  -d @phases/15-ai-sdlc-integration/fixtures/valid/execute-pipeline.json | jq

# Trigger SRE -> Triage closed loop (--sre-review)
curl -sS -X POST http://127.0.0.1:8015/sdlc/sre/incident-review \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"acme-fin","incident_id":"INC-2048","summary":"Latency spike","impacted_phase":"08-model-inference-routing","follow_up_title":"Add circuit breaker alert"}' | jq

# Run smoke test, full Gate F suite, boundary regression, and DevSecOps scan
./phases/15-ai-sdlc-integration/scripts/smoke-test.sh
./phases/15-ai-sdlc-integration/scripts/validate.sh
uv run pytest tests/boundary -v
./scripts/devsecops-scan.sh --phase 15-ai-sdlc-integration

# Optional LocalStack + Terraform setup and cleanup
./phases/15-ai-sdlc-integration/scripts/setup.sh
./phases/15-ai-sdlc-integration/scripts/deploy.sh
./phases/15-ai-sdlc-integration/scripts/destroy.sh
```
