# Local Testing Guide — Phase 03 (Workflow Orchestration)

Standalone instructions and **input parameter reference** for testing Phase 03 on an **8 GB RAM Mac**.

> **Important Swagger UI order:**
> 1. Run `GET /health`, `GET /ready`, and `POST /executions` with default values (`pause_after_step: null`) for a happy-path `SUCCEEDED` run.
> 2. Calling `POST /executions/{id}/resume` or `POST /executions/{id}/cancel` on a `SUCCEEDED` workflow intentionally returns `409 INVALID_TRANSITION`. To test **pause & resume**, start a run with `"pause_after_step": "validate"` (returns `200` with `status: "PAUSED"` and `next_step_index: 2`), inspect `GET /executions/{id}`, then call `POST /executions/{id}/resume`.
> 3. Reusing the exact same `"idempotency_key"` returns the original execution (`"deduplicated": true`) without re-running steps.

---

## 1. Input Parameters & Sample Test Values

### `POST /executions` (`StartExecutionRequest`)

| Field | Type | Required | Allowed Values / Bounds | Sample Value |
| :--- | :--- | :---: | :--- | :--- |
| `execution_id` | `string` | No (auto) | Min `3` chars | `"exec-local-001"` |
| `tenant_id` | `string` | **Yes** | `^[a-zA-Z0-9_-]+$` (`1–64` chars) | `"acme-fin"` |
| `actor_id` | `string` | **Yes** | `1–64` chars | `"wf-operator-01"` |
| `category` | `enum` | **Yes** | `knowledge-query`, `incident-triage`, `access-request`, `deployment-approval` | `"knowledge-query"` |
| `payload` | `object` | No (`{}`) | Any JSON object (empty `{}` fails `ValidateRequest`) | `{"question": "Summarize SLA"}` |
| `idempotency_key` | `string \| null` | No (`null`) | `1–64` chars | `"wf-local-001"` |
| `pause_after_step` | `enum \| null` | No (`null`) | `receive`, `validate`, `process`, `verify`, `complete` | `null` (or `"validate"`) |
| `simulate_transient_failures` | `int` | No (`0`) | `0 – 5` (`<= 2` recovers; `> 2` exhausts retries -> `FAILED`) | `0` |
| `simulate_permanent_error` | `bool` | No (`false`) | `true` triggers immediate `FAILED` (`0` retries) | `false` |
| `simulate_malformed_output` | `bool` | No (`false`) | `true` triggers `MALFORMED_OUTPUT` -> `FAILED` | `false` |
| `simulate_step_delay_seconds` | `float` | No (`0.0`) | `0.0 – 10.0` (`> 1.5` triggers `504 TIMED_OUT`) | `0.0` |
| `simulate_primary_unavailable` | `bool` | No (`false`) | `true` triggers standby failover (`failover_used: true`) | `false` |

### `POST /executions/{execution_id}/resume` (`ResumeExecutionRequest`, optional body)

| Field | Type | Default | Purpose |
| :--- | :--- | :---: | :--- |
| `clear_pause` | `bool` | `true` | Clears `pause_after_step` so workflow completes |
| `override_transient_failures` | `int \| null` | `null` (`0–5`) | Override remaining transient faults on resume |
| `override_step_delay_seconds` | `float \| null` | `null` (`0.0–10.0`) | Override step delay on resume |

### Environment Variable Overrides (`.env` / shell)

| Variable | Default | Purpose | Fault Test Example |
| :--- | :---: | :--- | :--- |
| `WORKFLOW_PORT` | `8003` | Uvicorn listening port | `99999` -> `WorkflowConfigError` |
| `WORKFLOW_MAX_RETRIES` | `2` | Bounded retries for `ProcessTask` | `0` -> fails on first transient error |
| `WORKFLOW_STEP_TIMEOUT_SECONDS` | `1.5` | Max duration per step | `0.05` -> triggers `TIMED_OUT` |
| `WORKFLOW_FAILOVER_ENABLED` | `true` | Standby worker fallback switch | `false` -> primary down causes `FAILED` |

---

## 2. Local Python & Swagger UI Testing

```bash
./phases/03-workflow-orchestration/scripts/smoke-test.sh
./phases/03-workflow-orchestration/scripts/run-local.sh
```

Open **`http://127.0.0.1:8003/docs`** in Chrome, or test with `curl`:

```bash
# Happy path (SUCCEEDED)
curl -s -X POST http://127.0.0.1:8003/executions \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"acme-fin","actor_id":"wf-operator-01","category":"knowledge-query","payload":{"question":"SLA summary"},"idempotency_key":"wf-demo-1"}' | python3 -m json.tool

# Pause after 'validate' then resume cleanly
EXEC_ID=$(curl -s -X POST http://127.0.0.1:8003/executions \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"acme-fin","actor_id":"wf-operator-01","category":"knowledge-query","payload":{"question":"Pause test"},"pause_after_step":"validate"}' | python3 -c 'import sys,json; print(json.load(sys.stdin)["execution_id"])')
curl -s -X POST "http://127.0.0.1:8003/executions/${EXEC_ID}/resume" -H "Content-Type: application/json" -d '{"clear_pause":true}' | python3 -m json.tool
```

## 3. Automated Validation & DevSecOps Scans

```bash
./phases/03-workflow-orchestration/scripts/validate.sh
./scripts/devsecops-scan.sh --phase 03-workflow-orchestration
```

## 4. Docker / Colima & Scoped LocalStack (`stepfunctions,lambda,logs`)

```bash
make colima-start
./phases/03-workflow-orchestration/scripts/run-docker.sh
curl -s http://localhost:8003/ready | python3 -m json.tool
make container-scan PHASE=03-workflow-orchestration
PLATFORM_ENV=docker ./phases/03-workflow-orchestration/scripts/destroy.sh

PLATFORM_ENV=localstack ./phases/03-workflow-orchestration/scripts/deploy.sh
terraform -chdir=phases/03-workflow-orchestration/infrastructure/terraform init
terraform -chdir=phases/03-workflow-orchestration/infrastructure/terraform plan
PLATFORM_ENV=localstack ./phases/03-workflow-orchestration/scripts/destroy.sh
make colima-stop
```
