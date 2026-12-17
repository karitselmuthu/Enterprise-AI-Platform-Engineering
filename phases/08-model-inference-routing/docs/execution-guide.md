# Step 10 Execution Guide — Phase 08

1. **Local smoke test:** `./phases/08-model-inference-routing/scripts/smoke-test.sh`
2. **Swagger UI (`http://127.0.0.1:8008/docs`):** `./phases/08-model-inference-routing/scripts/run-local.sh`
3. **Full automated suite (17 tests, 9 categories):** `./phases/08-model-inference-routing/scripts/validate.sh`
4. **Docker / Colima (`256m` memory limit):**
   ```bash
   make colima-start
   ./phases/08-model-inference-routing/scripts/run-docker.sh
   curl -s http://localhost:8008/ready | python3 -m json.tool
   PLATFORM_ENV=docker ./phases/08-model-inference-routing/scripts/destroy.sh
   make colima-stop
   ```
5. **LocalStack (`ssm,logs,iam`):**
   ```bash
   PLATFORM_ENV=localstack ./phases/08-model-inference-routing/scripts/deploy.sh
   PLATFORM_ENV=localstack ./phases/08-model-inference-routing/scripts/destroy.sh
   ```
