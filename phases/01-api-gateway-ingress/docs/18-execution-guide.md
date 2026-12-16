# 18 — Execution Guide

> **Phase:** `01-api-gateway-ingress`

## Progressive Execution Stages (8 GB Mac Friendly)

1. **Local Python:**
   ```bash
   ./phases/01-api-gateway-ingress/scripts/run-local.sh
   ```
   Open Swagger UI at `http://127.0.0.1:8001/docs` or run the automated smoke test:
   ```bash
   ./phases/01-api-gateway-ingress/scripts/smoke-test.sh
   ```
2. **Docker / Colima (capped at 256 MB for app):**
   ```bash
   make colima-start
   ./phases/01-api-gateway-ingress/scripts/run-docker.sh
   ```
3. **LocalStack (scoped to `apigateway,lambda,iam,logs`, max 1024 MB):**
   ```bash
   PLATFORM_ENV=localstack ./phases/01-api-gateway-ingress/scripts/deploy.sh
   ```
4. **Cleanup:**
   ```bash
   PLATFORM_ENV=localstack ./phases/01-api-gateway-ingress/scripts/destroy.sh
   make colima-stop
   ```
