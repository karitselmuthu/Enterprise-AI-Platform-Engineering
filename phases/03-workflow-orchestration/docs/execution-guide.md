# Execution Guide — Phase 03 (Workflow Orchestration)

See [LOCAL_TESTING.md](../LOCAL_TESTING.md) for Swagger UI endpoint ordering, exact parameter tables, sample payloads, fault triggers, and `curl`/Docker/LocalStack commands.

## Execution Progression (8 GB Mac)
1. **Local Python Smoke & Server:** `./phases/03-workflow-orchestration/scripts/smoke-test.sh` and `./phases/03-workflow-orchestration/scripts/run-local.sh` (`http://127.0.0.1:8003/docs`)
2. **Automated Validation & DevSecOps:** `./phases/03-workflow-orchestration/scripts/validate.sh` and `./scripts/devsecops-scan.sh --phase 03-workflow-orchestration`
3. **Containerized Execution (`256m` cap):** `make colima-start && ./phases/03-workflow-orchestration/scripts/run-docker.sh`
4. **LocalStack (`stepfunctions,lambda,logs,iam`):** `PLATFORM_ENV=localstack ./phases/03-workflow-orchestration/scripts/deploy.sh`
