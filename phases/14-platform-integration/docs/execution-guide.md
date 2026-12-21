# Step 10 — Execution Guide (`14-platform-integration`)

## 1. Local In-Process Gate E Execution (Recommended for 8 GB Mac)

The Gate E composition harness mounts all `01`–`13` FastAPI applications inside `PlatformRuntime` via `TestClient` so full 13-layer flows run with sub-second startup and `< 512 MB` RAM.

```bash
# 1. Single-command 13-layer smoke test
./phases/14-platform-integration/scripts/smoke-test.sh

# 2. Interactive FastAPI server & Swagger UI (http://127.0.0.1:8014/docs)
./phases/14-platform-integration/scripts/run-local.sh
```

Verify readiness once the server starts:

```bash
curl -sS http://127.0.0.1:8014/health
curl -sS http://127.0.0.1:8014/ready
```

Run a complete Gate E request and inspect status:

```bash
curl -sS -X POST http://127.0.0.1:8014/platform/execute \
  -H "Content-Type: application/json" \
  -d @phases/14-platform-integration/fixtures/valid/execute-request.json

curl -sS http://127.0.0.1:8014/platform/status
```

## 2. Optional Scoped LocalStack & Terraform Flow

When validating the scoped AWS infrastructure (`apigateway,lambda,stepfunctions,dynamodb,sqs,s3,logs`):

```bash
make colima-start
./phases/14-platform-integration/scripts/setup.sh
./phases/14-platform-integration/scripts/deploy.sh
./phases/14-platform-integration/scripts/destroy.sh
make colima-stop
```

## 3. Container Image Build & Scan (Optional with Colima)

```bash
docker compose -f phases/14-platform-integration/docker-compose.yaml build
make container-scan PHASE=14-platform-integration
docker compose -f phases/14-platform-integration/docker-compose.yaml down -v
```
