# Local Testing Guide — Phase 02 (Compute and Runtime)

Standalone instructions for testing Phase 02 on an **8 GB RAM Mac**.

## 1. Local Python Runtime & Swagger UI

```bash
./phases/02-compute-runtime/scripts/smoke-test.sh
./phases/02-compute-runtime/scripts/run-local.sh
```
Open **`http://127.0.0.1:8002/docs`** (Swagger UI), `/health`, `/ready`, or `/runtime/status`.

Sample task execution with `curl`:
```bash
curl -s -X POST http://127.0.0.1:8002/tasks/execute \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"acme-fin","actor_id":"local-dev","category":"knowledge-query","payload":{"question":"Check runtime"}}' | python3 -m json.tool
```

## 2. Automated Test Suite (`ruff` + `pytest` + Coverage)

```bash
./phases/02-compute-runtime/scripts/validate.sh
```

## 3. Docker / Colima Container Lifecycle (`256m` cap)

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

## 4. Scoped LocalStack (`ecs,ecr,logs`) & Terraform

```bash
PLATFORM_ENV=localstack ./phases/02-compute-runtime/scripts/deploy.sh
terraform -chdir=phases/02-compute-runtime/infrastructure/terraform init
terraform -chdir=phases/02-compute-runtime/infrastructure/terraform plan
PLATFORM_ENV=localstack ./phases/02-compute-runtime/scripts/destroy.sh
make colima-stop
```
