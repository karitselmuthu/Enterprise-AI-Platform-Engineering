# Local Testing Guide — Phase 04 (State and Agent Memory Management)

Standalone instructions and **input parameter reference** for testing Phase 04 on an **8 GB RAM Mac**.

> **Important Swagger UI order:**
> 1. Check `GET /health` and `GET /ready`.
> 2. Write state first with `PUT /state/{tenant_id}/{state_key}` (leave `"expected_version": null` for upsert or `0` for create-only), then inspect via `GET /state/{tenant_id}/{state_key}` before running `DELETE /state/{tenant_id}/{state_key}`.
> 3. Supplying an optional `X-Tenant-ID` header that differs from `{tenant_id}` intentionally triggers `403 TENANT_ISOLATION_VIOLATION`.

---

## 1. Input Parameters & Sample Test Values

### `PUT /state/{tenant_id}/{state_key}` (`StatePutRequest`)

| Field / Param | Type | Required | Allowed Values / Bounds | Sample Value |
| :--- | :--- | :---: | :--- | :--- |
| `tenant_id` (path) | `string` | **Yes** | `^[a-zA-Z0-9_-]+$` | `"acme-fin"` |
| `state_key` (path) | `string` | **Yes** | State or execution identifier | `"exec-checkpoint-001"` |
| `X-Tenant-ID` (header) | `string` | No | When set, must equal `tenant_id` (`403` otherwise) | `"acme-fin"` |
| `data` | `object` | **Yes** | Any JSON object (`extra` body fields forbidden) | `{"status": "PAUSED", "next_step_index": 2}` |
| `expected_version` | `int \| null` | No (`null`) | `>= 0` (`null` upserts; wrong version -> `409 VERSION_CONFLICT`) | `null` |
| `ttl_seconds` | `int \| null` | No (`null`) | `1 – 2592000` (above max -> `422 TTL_LIMIT_EXCEEDED`) | `3600` |

### `PUT /memory/{tenant_id}/{session_id}` (`MemoryPutRequest`)

| Field / Param | Type | Required | Allowed Values / Bounds | Sample Value |
| :--- | :--- | :---: | :--- | :--- |
| `session_id` (path) | `string` | **Yes** | Agent session identifier | `"sess-001"` |
| `memory_key` | `string` | **Yes** | `^[a-zA-Z0-9_.:-]+$` (`1–128` chars) | `"user-pref-region"` |
| `memory_type` | `enum` | No (`"episodic"`) | `episodic`, `semantic`, `preference` | `"preference"` |
| `content` | `object` | **Yes** | JSON object (keys `token`, `secret`, `password`, `api_key` auto-redacted) | `{"preferred_region": "us-east-1"}` |
| `ttl_seconds` | `int \| null` | No (`86400`) | `1 – 2592000` | `86400` |

### Environment Variable Overrides (`.env` / shell)

| Variable | Default | Purpose | Fault Test Example |
| :--- | :---: | :--- | :--- |
| `STATE_PORT` | `8004` | Uvicorn listening port | `99999` -> `StateConfigError` |
| `STATE_BACKEND` | `sqlite` | Persistence backend (`sqlite` \| `dynamodb`) | `postgres` -> `StateConfigError` |
| `STATE_TABLE_NAME` | `eaipe-phase04-state` | DynamoDB single-table name when `STATE_BACKEND=dynamodb` | Uncreated table -> `503 STORAGE_UNAVAILABLE` |
| `STATE_MAX_TTL_SECONDS` | `2592000` | Upper retention cap | `10` with `ttl_seconds=60` -> `422` |
| `STATE_MAX_RECORDS_PER_SESSION` | `100` | Session memory cap | `2` -> `429 SESSION_MEMORY_LIMIT` |
| `STATE_FAILOVER_ENABLED` | `true` | Replica fallback toggle | `false` -> primary down causes `503` |

---

## 2. Local Python & Swagger UI Testing

```bash
./phases/04-state-agent-memory/scripts/smoke-test.sh
./phases/04-state-agent-memory/scripts/run-local.sh
```

Open **`http://127.0.0.1:8004/docs`** or test with `curl`:

```bash
# Write state checkpoint (returns version=1)
curl -s -X PUT http://127.0.0.1:8004/state/acme-fin/exec-demo-1 \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: acme-fin" \
  -d '{"data":{"status":"PAUSED","next_step_index":2},"expected_version":0,"ttl_seconds":3600}' | python3 -m json.tool

# Store memory entry (sensitive keys auto-redacted)
curl -s -X PUT http://127.0.0.1:8004/memory/acme-fin/sess-demo-1 \
  -H "Content-Type: application/json" \
  -d '{"memory_key":"user-pref","memory_type":"preference","content":{"region":"us-east-1","api_key":"demo-value"}}' | python3 -m json.tool
```

## 3. Automated Validation, Boundary B-03 & DevSecOps Scans

```bash
./phases/04-state-agent-memory/scripts/validate.sh
uv run pytest tests/boundary -v
./scripts/devsecops-scan.sh --phase 04-state-agent-memory
```

## 4. Docker / Colima & Scoped LocalStack (`dynamodb,logs`)

```bash
make colima-start
./phases/04-state-agent-memory/scripts/run-docker.sh
curl -s http://localhost:8004/ready | python3 -m json.tool
make container-scan PHASE=04-state-agent-memory
PLATFORM_ENV=docker ./phases/04-state-agent-memory/scripts/destroy.sh

PLATFORM_ENV=localstack ./phases/04-state-agent-memory/scripts/deploy.sh
terraform -chdir=phases/04-state-agent-memory/infrastructure/terraform init
terraform -chdir=phases/04-state-agent-memory/infrastructure/terraform plan
PLATFORM_ENV=localstack ./phases/04-state-agent-memory/scripts/destroy.sh
make colima-stop
```

## 5. DynamoDB Backend & Opt-In AWS Sandbox Testing

```bash
# Run the service against LocalStack or AWS DynamoDB
STATE_BACKEND=dynamodb STATE_TABLE_NAME=eaipe-phase04-state ./phases/04-state-agent-memory/scripts/run-local.sh

# Opt-in live AWS Sandbox contract test (skipped by default)
RUN_AWS_SANDBOX_TESTS=1 STATE_TABLE_NAME=eaipe-phase04-state-sandbox \
  PYTHONPATH=shared/src:reference-app/src:phases/04-state-agent-memory/src \
  uv run pytest phases/04-state-agent-memory/tests/integration/test_aws_dynamodb_sandbox.py -v
```
