# Execution Guide — Compute and Runtime

> **Phase:** `02-compute-runtime`

1. **Local Python Execution:**
   ```bash
   ./phases/02-compute-runtime/scripts/run-local.sh
   ```
   Verify `http://127.0.0.1:8002/health`, `http://127.0.0.1:8002/ready`, and `http://127.0.0.1:8002/docs`, or run:
   ```bash
   ./phases/02-compute-runtime/scripts/smoke-test.sh
   ```
2. **Container Execution (Docker / Colima, `256m` memory cap):**
   ```bash
   make colima-start
   ./phases/02-compute-runtime/scripts/run-docker.sh
   curl -s http://localhost:8002/runtime/status | python3 -m json.tool
   ```
3. **LocalStack ECS/ECR/Logs Infrastructure Validation:**
   ```bash
   PLATFORM_ENV=localstack ./phases/02-compute-runtime/scripts/deploy.sh
   terraform -chdir=phases/02-compute-runtime/infrastructure/terraform init
   terraform -chdir=phases/02-compute-runtime/infrastructure/terraform plan
   ```
4. **Cleanup:**
   ```bash
   PLATFORM_ENV=localstack ./phases/02-compute-runtime/scripts/destroy.sh
   PLATFORM_ENV=docker ./phases/02-compute-runtime/scripts/destroy.sh
   make colima-stop
   ```
