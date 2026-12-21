# Step 10 — Execution Guide

Follow [LOCAL_TESTING.md](../LOCAL_TESTING.md) for the full Swagger UI sequence, headers, payloads, and LocalStack/Docker execution steps.

## Quick Commands

```bash
# 1. Start local FastAPI server (:8010)
./phases/10-security-governance/scripts/run-local.sh

# 2. Run smoke test (in-process allow, RBAC deny, injection block, output redaction)
./phases/10-security-governance/scripts/smoke-test.sh

# 3. Run full unit/security/failure-injection/recovery pytest suite
./phases/10-security-governance/scripts/validate.sh

# 4. Run LocalStack IAM / KMS / Secrets Manager / CloudWatch Logs
docker compose -f phases/10-security-governance/infrastructure/localstack/compose.yaml up -d
./phases/10-security-governance/scripts/deploy.sh
./phases/10-security-governance/scripts/destroy.sh
```
