# Step 10 Execution Guide — Phase 07

1. **Local smoke test:** `./phases/07-data-ingestion-rag/scripts/smoke-test.sh`
2. **Swagger UI (`http://127.0.0.1:8007/docs`):** `./phases/07-data-ingestion-rag/scripts/run-local.sh`
3. **Full automated suite (15 tests, 9 categories):** `./phases/07-data-ingestion-rag/scripts/validate.sh`
4. **Docker / Colima (`256m` memory cap):**
   ```bash
   make colima-start
   ./phases/07-data-ingestion-rag/scripts/run-docker.sh
   curl -s http://localhost:8007/ready | python3 -m json.tool
   PLATFORM_ENV=docker ./phases/07-data-ingestion-rag/scripts/destroy.sh
   make colima-stop
   ```
5. **LocalStack (`s3,logs,iam`):**
   ```bash
   PLATFORM_ENV=localstack ./phases/07-data-ingestion-rag/scripts/deploy.sh
   PLATFORM_ENV=localstack ./phases/07-data-ingestion-rag/scripts/destroy.sh
   ```
