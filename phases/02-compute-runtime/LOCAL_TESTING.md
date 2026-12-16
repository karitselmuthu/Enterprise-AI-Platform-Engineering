# Local Testing Guide — Phase 02 (Compute and Runtime)

Standalone instructions and **input parameter reference** for testing Phase 02 on an **8 GB RAM Mac**.

> **Important endpoint order:** Test `/health`, `/ready`, `/runtime/status`, and `POST /tasks/execute` **before** calling `POST /runtime/drain`. Calling `/runtime/drain` simulates a `SIGTERM` shutdown and puts the running instance into `stopped` state (where `/tasks/execute` intentionally returns `503 RUNTIME_NOT_READY`), so restart `./scripts/run-local.sh` afterward to get a fresh `ready` instance.

---

## 1. Input Parameters & Sample Test Values

### `POST /tasks/execute`

| Field | Type | Required | Allowed Values / Bounds | Sample Value |
| :--- | :--- | :---: | :--- | :--- |
| `task_id` | `string` | No (auto UUID) | `1–64` chars | `"rt-local-001"` |
| `tenant_id` | `string` | **Yes** | `1–64` chars | `"acme-fin"` |
| `actor_id` | `string` | **Yes** | `1–64` chars | `"local-dev"` |
| `category` | `enum` | **Yes** | `knowledge-query`, `incident-triage`, `access-request`, `deployment-approval` | `"knowledge-query"` |
| `payload` | `object` | No (`{}`) | Any JSON object | `{"question": "Check runtime"}` |
| `simulated_duration_seconds` | `float` | No (`0.0`) | `0.0 – 30.0` (values `> 2.0` trigger `504 TASK_TIMEOUT`) | `0.0` |

**Scenario payloads:**
- **Happy path (`200 OK`):** `simulated_duration_seconds: 0.0`
- **Timeout fault (`504 TASK_TIMEOUT`):** `simulated_duration_seconds: 2.5`
- **Invalid category (`422`):** `"category": "invalid-cat"`

### Environment Variable Overrides (`.env` / shell)

| Variable | Default | Purpose | Fault Test Example |
| :--- | :---: | :--- | :--- |
| `RUNTIME_PORT` | `8002` | Uvicorn listening port | `99999` → fails fast on boot |
| `RUNTIME_MAX_CONCURRENT_TASKS` | `8` | Max simultaneous tasks | `0` → `RuntimeConfigError` |
| `RUNTIME_TASK_TIMEOUT_SECONDS` | `2.0` | Task timeout budget | `0.05` → triggers `504` easily |
| `RUNTIME_SHUTDOWN_GRACE_SECONDS` | `5.0` | Max drain wait on `SIGTERM` | `1.0` |
| `RUNTIME_MEMORY_LIMIT_MB` | `256` | RSS memory guard ceiling | `10` → triggers `503 MEMORY_LIMIT_EXCEEDED` |

---

## 2. Local Python Runtime & Swagger UI

```bash
./phases/02-compute-runtime/scripts/smoke-test.sh
./phases/02-compute-runtime/scripts/run-local.sh
```
Open **`http://127.0.0.1:8002/docs`** (Swagger UI), `/health`, `/ready`, or `/runtime/status`.

Sample `curl`:
```bash
curl -s -X POST http://127.0.0.1:8002/tasks/execute \
  -H "Content-Type: application/json" \
  -d '{"task_id":"rt-local-001","tenant_id":"acme-fin","actor_id":"local-dev","category":"knowledge-query","payload":{"question":"Check runtime"},"simulated_duration_seconds":0.0}' | python3 -m json.tool
```

## 3. Automated Test Suite (`ruff` + `pytest` + Coverage)

```bash
./phases/02-compute-runtime/scripts/validate.sh
```

## 4. Docker / Colima Container Lifecycle (`256m` cap)

```bash
make colima-start
./phases/02-compute-runtime/scripts/run-docker.sh
curl -s http://localhost:8002/health | python3 -m json.tool
curl -s http://localhost:8002/ready | python3 -m json.tool
curl -s http://localhost:8002/runtime/status | python3 -m json.tool
```
Test graceful `SIGTERM` drain in container & clean up:
```bash
docker stop -t 10 eaipe-02-compute-runtime
PLATFORM_ENV=docker ./phases/02-compute-runtime/scripts/destroy.sh
```

## 5. Scoped LocalStack (`ecs,ecr,logs`) & Terraform

```bash
PLATFORM_ENV=localstack ./phases/02-compute-runtime/scripts/deploy.sh
terraform -chdir=phases/02-compute-runtime/infrastructure/terraform init
terraform -chdir=phases/02-compute-runtime/infrastructure/terraform plan
PLATFORM_ENV=localstack ./phases/02-compute-runtime/scripts/destroy.sh
make colima-stop
```
