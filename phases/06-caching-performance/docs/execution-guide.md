# Step 10 Execution Guide — Phase 06

Progressive execution follows the 8 GB RAM Mac workflow:

1. **Local Python smoke test:**
   ```bash
   ./phases/06-caching-performance/scripts/smoke-test.sh
   ```
2. **Baseline vs. cached benchmark:**
   ```bash
   ./phases/06-caching-performance/scripts/benchmark.sh
   ```
3. **Interactive Swagger UI (`http://127.0.0.1:8006/docs`):**
   ```bash
   ./phases/06-caching-performance/scripts/run-local.sh
   ```
4. **Docker / Colima container execution (`256m` memory limit):**
   ```bash
   make colima-start
   ./phases/06-caching-performance/scripts/run-docker.sh
   curl -s http://localhost:8006/ready | python3 -m json.tool
   PLATFORM_ENV=docker ./phases/06-caching-performance/scripts/destroy.sh
   make colima-stop
   ```
5. **LocalStack (`dynamodb,ssm,logs,iam`) Terraform apply & teardown:**
   ```bash
   PLATFORM_ENV=localstack ./phases/06-caching-performance/scripts/deploy.sh
   PLATFORM_ENV=localstack ./phases/06-caching-performance/scripts/destroy.sh
   ```
