# Local Testing Guide — Phase 01 (API Gateway and Ingress)

This guide keeps all local testing, **input parameter values**, benchmarking, fault-injection, Docker/Colima, and LocalStack verification steps in one standalone reference for an **8 GB RAM Mac**.

> **Swagger UI note:** Unlike Phase 02, Phase 01 has no `/drain` endpoint that moves the server to `stopped`. However, `/api/v1/requests`, `/api/v1/requests/validate`, and `/metrics` require clicking **Authorize** in Swagger UI with a Bearer JWT first (`401 UNAUTHORIZED` otherwise), `GET /metrics` requires an `admin` role or `metrics:read` scope (`403 FORBIDDEN` for `analyst`), and repeated calls exceeding `RATE_LIMIT_REQUESTS` (`60`/min by default) return `429` until the window resets.

---

## 0. Input Parameters & Sample Test Values

### Required Headers (`POST /api/v1/requests` & `/validate`, `GET /metrics`)

| Header | Required | Value |
| :--- | :---: | :--- |
| `Authorization` | **Yes** | `Bearer <jwt_from_step_1.4>` |
| `Content-Type` | **Yes (POST)** | `application/json` |
| `X-Correlation-ID` | No (auto UUID) | `"local-curl-001"` (`a-zA-Z0-9._-`, max 64 chars) |

### Request Body (`POST /api/v1/requests` & `POST /api/v1/requests/validate`)

| Field | Type | Required | Allowed Values / Bounds | Sample Value |
| :--- | :--- | :---: | :--- | :--- |
| `request_id` | `string` | No (auto UUID) | `1–64` chars | `"req-local-001"` |
| `tenant_id` | `string` | **Yes** | `^[a-zA-Z0-9_-]+$` (`1–64` chars, must match JWT `tenant_id` unless `admin`) | `"acme-fin"` |
| `actor_id` | `string` | **Yes** | `1–64` chars | `"analyst-01"` |
| `category` | `enum` | **Yes** | `knowledge-query`, `incident-triage`, `access-request`, `deployment-approval` | `"knowledge-query"` |
| `payload` | `object` | **Yes** | Any JSON object (`extra` top-level keys forbidden) | `{"question": "What is the SLA?"}` |

### JWT Claims & Role Permissions (`config/gateway.yaml`)

| Role | Permitted Categories | Permitted Scopes |
| :--- | :--- | :--- |
| `analyst` | `knowledge-query` | `requests:submit`, `requests:validate` |
| `engineer` | `knowledge-query`, `incident-triage`, `access-request` | `requests:submit`, `requests:validate` |
| `secops` | `knowledge-query`, `incident-triage`, `access-request` | `requests:submit`, `requests:validate` |
| `release` | `knowledge-query`, `deployment-approval` | `requests:submit`, `requests:validate` |
| `admin` | All 4 categories + cross-tenant | All routes including `GET /metrics` (`metrics:read`) |

---

## 1. Local Python Testing (Fastest, Minimal RAM)

### 1.1 Environment Setup
```bash
uv sync --all-extras
```

### 1.2 Smoke Test (All 5 Core Endpoints)
```bash
./phases/01-api-gateway-ingress/scripts/smoke-test.sh
```
Expected result:
- `GET /health` → `200`
- `GET /ready` → `200`
- `POST /api/v1/requests/validate` → `200` (`status: "validated"`, `backend.calls == 0`)
- `POST /api/v1/requests` → `202` (`status: "accepted"`)

### 1.3 Run Live Local Server & Swagger UI
```bash
./phases/01-api-gateway-ingress/scripts/run-local.sh
```
Open Swagger UI in your browser: `http://127.0.0.1:8001/docs`

### 1.4 Generate a Local Test JWT & Test with `curl`
In a second terminal:
```bash
TOKEN=$(PYTHONPATH=phases/01-api-gateway-ingress/src uv run python -c '
from config.settings import load_settings
from handlers.authentication import issue_jwt
s = load_settings()
print(issue_jwt(s, subject="local-dev", tenant_id="acme-fin", role="analyst", scopes=["requests:submit", "requests:validate"]))
')

curl -s -X POST http://127.0.0.1:8001/api/v1/requests \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -H "X-Correlation-ID: local-curl-001" \
  -d '{"tenant_id":"acme-fin","actor_id":"local-dev","category":"knowledge-query","payload":{"question":"How does Phase 01 work?"}}' | python3 -m json.tool
```

---

## 2. Automated Test Suites

### 2.1 Regenerate All 1,450 Synthetic Fixtures
```bash
python3 phases/01-api-gateway-ingress/scripts/generate-test-data.py
```

### 2.2 Full Phase 01 Validation (`ruff` + `pytest` + JUnit + Coverage)
```bash
./phases/01-api-gateway-ingress/scripts/validate.sh
```

### 2.3 Failure Injection & Edge Cases (`FI-001`–`FI-012`)
```bash
./phases/01-api-gateway-ingress/scripts/inject-failure.sh
```

### 2.4 Recovery & Failover Verification
```bash
./phases/01-api-gateway-ingress/scripts/recovery-check.sh
```

### 2.5 Repo-Wide Unit & Structure Checks
```bash
./scripts/validate-repo-structure.sh
make test
```

---

## 3. Docker / Colima Testing (Capped for 8 GB Mac)

Start Colima with 2 CPUs and 3 GiB RAM, run only the Phase 01 gateway container (`256m` memory limit), and verify `/health`:
```bash
make colima-start
./phases/01-api-gateway-ingress/scripts/run-docker.sh
curl -s http://localhost:8001/health | python3 -m json.tool
```

Stop and remove the Phase 01 container when finished:
```bash
docker compose -f phases/01-api-gateway-ingress/docker-compose.yaml down
```

---

## 4. LocalStack & Terraform Testing

Run scoped LocalStack (`apigateway,lambda,iam,logs`, `1024m` cap) and validate Terraform provisioning:
```bash
PLATFORM_ENV=localstack ./phases/01-api-gateway-ingress/scripts/deploy.sh
terraform -chdir=phases/01-api-gateway-ingress/infrastructure/terraform init
terraform -chdir=phases/01-api-gateway-ingress/infrastructure/terraform plan
```

Destroy LocalStack resources and stop Colima to reclaim host RAM:
```bash
terraform -chdir=phases/01-api-gateway-ingress/infrastructure/terraform destroy -auto-approve
PLATFORM_ENV=localstack ./phases/01-api-gateway-ingress/scripts/destroy.sh
make colima-stop
```
