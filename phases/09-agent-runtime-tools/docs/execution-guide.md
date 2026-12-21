# Step 10 Execution Guide — Phase 09

1. **Local smoke test:** `./phases/09-agent-runtime-tools/scripts/smoke-test.sh`
2. **Swagger UI (`http://127.0.0.1:8009/docs`):** `./phases/09-agent-runtime-tools/scripts/run-local.sh`
3. **Automated suite (17 tests, 9 categories):** `./phases/09-agent-runtime-tools/scripts/validate.sh`
4. **Docker / Colima (`256m` memory cap):**
   ```bash
   make colima-start
   ./phases/09-agent-runtime-tools/scripts/run-docker.sh
   curl -s http://localhost:8009/ready | python3 -m json.tool
   PLATFORM_ENV=docker ./phases/09-agent-runtime-tools/scripts/destroy.sh
   make colima-stop
   ```
5. **LocalStack (`dynamodb,logs,lambda,iam`):**
   ```bash
   PLATFORM_ENV=localstack ./phases/09-agent-runtime-tools/scripts/deploy.sh
   PLATFORM_ENV=localstack ./phases/09-agent-runtime-tools/scripts/destroy.sh
   ```
