# Test Results — 16-e2e-failure-resilience

> **Question answered:** What evidence proves the implementation works?

## 1. Local Automated Suite (`13 passed`, `89%` coverage, `ruff` + DevSecOps Clean)

| Suite | Command | Outcome | Notes |
| :--- | :--- | :---: | :--- |
| Unit | `uv run pytest phases/16-e2e-failure-resilience/tests/unit -v` | **PASSED (3/3)** | Settings, ASL workflow contract, Lambda HTTP v2 + Step Functions task actions & exceptions |
| Integration | `uv run pytest phases/16-e2e-failure-resilience/tests/integration -v` | **PASSED (1/1)** | Baseline API Gateway -> Lambda -> Step Functions -> DynamoDB/S3 + CloudWatch Logs |
| Negative | `uv run pytest phases/16-e2e-failure-resilience/tests/negative -v` | **PASSED (2/2)** | Fault gate blocked (`403`), payload hash conflict (`409 IDEMPOTENCY_CONFLICT`), missing ID (`404`) |
| Edge Cases | `uv run pytest phases/16-e2e-failure-resilience/tests/edge_cases -v` | **PASSED (2/2)** | Exact duplicate replay (`side_effect_count=1`), non-recoverable terminal resume blocked (`409`) |
| Failure Injection | `uv run pytest phases/16-e2e-failure-resilience/tests/failure_injection -v` | **PASSED (1/1)** | All 6 fault scenarios + DynamoDB outage (`503`) verified |
| Failover | `uv run pytest phases/16-e2e-failure-resilience/tests/failover -v` | **PASSED (1/1)** | Retry boundary: `fail_attempts=2` recovers (`3` total tries); `fail_attempts=3` -> `RETRIES_EXHAUSTED` |
| Recovery | `uv run pytest phases/16-e2e-failure-resilience/tests/recovery -v` | **PASSED (1/1)** | Checkpoint resume of both `INTERRUPTED` and `ARTIFACT_STORAGE_FAILURE` without duplicate tasks |
| Performance | `uv run pytest phases/16-e2e-failure-resilience/tests/performance -v` | **PASSED (1/1)** | 10 workflows executed well below `2500ms` local bound |
| Security | `uv run pytest phases/16-e2e-failure-resilience/tests/security -v` | **PASSED (1/1)** | Production fault lock (`PLATFORM_ENV=prod`), `ACCESS_DENIED`, secret redaction (`[REDACTED]`) |
| **Combined Phase Validation** | `./phases/16-e2e-failure-resilience/scripts/validate.sh` | **PASSED (13/13)** | `ruff check` (`0` errors), `89%` line coverage (`coverage.xml`, `junit.xml`) |
| **DevSecOps Scan** | `./scripts/devsecops-scan.sh --phase 16-e2e-failure-resilience` | **CLEAN** | `ruff` PASS, `gitleaks` PASS (`0` leaks), `trivy fs` `0/0/0`, `trivy config` `0/0/0`, `checkov` `88 passed, 0 failed` |

## 2. Live AWS Sandbox Validation (`ap-south-1`) & Teardown

| Check | Observed Live AWS Result (`ap-south-1`, Account `902510603662`) | Outcome |
| :--- | :--- | :---: |
| Terraform Apply & Teardown | `Apply complete! Resources: 28 added` -> `Destroy complete! Resources: 28 destroyed` | **PASSED** |
| Baseline + Idempotency | `POST /resilience/execute` (`202`) -> SFN `SUCCEEDED`, DDB `COMPLETED`, S3 `aws:kms`; repeat key -> `200` `idempotent_replay=true`, `side_effect_count=1` | **PASSED** |
| Transient & Exhausted Retry | `transient_task_error` recovered (`attempts=2`, SFN `SUCCEEDED`); `exhausted_retries` failed cleanly (`attempts=3`, SFN `FAILED` / `RETRIES_EXHAUSTED`, `artifact_written=false`) | **PASSED** |
| Interrupted & Storage Recovery | `interrupted_execution` (`INTERRUPTED`) & `artifact_storage_failure` (`FAILED`, `compensation_executed=true`) both resumed via `/resume` to `COMPLETED` with S3 manifests | **PASSED** |
| Denied Access & Budget/Logs | `denied_access` -> SFN `FAILED` (`ACCESS_DENIED`), `artifact_written=false`; Budget `15.0 USD`, S3 `7d` lifecycle, and logs verified in Lambda/SFN/APIGW groups | **PASSED** |
| **Deferred Scenarios** | Multi-region DNS failover, AWS FIS chaos, and live Ollama/AI_SDLC_Setup failures | **DEFERRED** |
