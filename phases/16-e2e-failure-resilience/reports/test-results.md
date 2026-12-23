# Test Results — 16-e2e-failure-resilience

> **Question answered:** What evidence proves the implementation works?

## 1. Local Automated Suite (`16 passed`, `85%` coverage, `ruff` + DevSecOps Clean)

| Suite | Command | Outcome | Notes |
| :--- | :--- | :---: | :--- |
| Unit | `uv run pytest phases/16-e2e-failure-resilience/tests/unit -v` | **PASSED (4/4)** | Settings, ASL workflow, Lambda worker actions/exceptions, `vpc_dns_probe` (`primary`/`secondary`) |
| Integration | `uv run pytest phases/16-e2e-failure-resilience/tests/integration -v` | **PASSED (3/3)** | Baseline APIGW -> Lambda -> SFN -> DDB/S3 + Logs; AI cascade (`malformed`, `timeout -> fallback`, `downstream failure`, honest raw Ollama gating) |
| Negative | `uv run pytest phases/16-e2e-failure-resilience/tests/negative -v` | **PASSED (2/2)** | Fault gate blocked (`403`), payload hash conflict (`409 IDEMPOTENCY_CONFLICT`), missing ID (`404`) |
| Edge Cases | `uv run pytest phases/16-e2e-failure-resilience/tests/edge_cases -v` | **PASSED (2/2)** | Exact duplicate replay (`side_effect_count=1`), non-recoverable terminal resume blocked (`409`) |
| Failure Injection | `uv run pytest phases/16-e2e-failure-resilience/tests/failure_injection -v` | **PASSED (1/1)** | All 6 fault scenarios + DynamoDB outage (`503`) verified |
| Failover | `uv run pytest phases/16-e2e-failure-resilience/tests/failover -v` | **PASSED (1/1)** | Retry boundary: `fail_attempts=2` recovers (`3` total tries); `fail_attempts=3` -> `RETRIES_EXHAUSTED` |
| Recovery | `uv run pytest phases/16-e2e-failure-resilience/tests/recovery -v` | **PASSED (1/1)** | Checkpoint resume of both `INTERRUPTED` and `ARTIFACT_STORAGE_FAILURE` without duplicate tasks |
| Performance | `uv run pytest phases/16-e2e-failure-resilience/tests/performance -v` | **PASSED (1/1)** | 10 workflows executed well below `2500ms` local bound |
| Security | `uv run pytest phases/16-e2e-failure-resilience/tests/security -v` | **PASSED (1/1)** | Production fault lock (`PLATFORM_ENV=prod`), `ACCESS_DENIED`, secret redaction (`[REDACTED]`) |
| **Combined Phase Validation** | `./phases/16-e2e-failure-resilience/scripts/validate.sh` | **PASSED (16/16)** | `ruff check` (`0` errors), `85%` line coverage (`coverage.xml`, `junit.xml`) |
| **DevSecOps Scan** | `./scripts/devsecops-scan.sh --phase 16-e2e-failure-resilience` | **CLEAN** | `ruff` PASS, `gitleaks` PASS (`0` leaks), `trivy fs` `0/0/0`, `trivy config` `0/0/0`, `checkov` `233 passed, 0 failed` |

## 2. Live Multi-Region AWS Sandbox (`ap-south-1` + `ap-southeast-1`), Route 53, FIS & AI Cascade

| Check | Observed Live AWS Result (Account `902510603662`) | Outcome |
| :--- | :--- | :---: |
| Multi-Region Apply & Teardown | `Apply complete! Resources: 93 added` (`ap-south-1` + `ap-southeast-1` + VPCs/Route53/FIS) -> `Destroy complete! Resources: 93 destroyed`; `0` active resources remain | **PASSED** |
| Primary & Secondary Execution | `ap-south-1` (`exec-3ba3a8f4cf`) & `ap-southeast-1` (`exec-717bbe5dfd`) both completed `SUCCEEDED` / DDB `COMPLETED` / S3 KMS SSE | **PASSED** |
| SFN Storage Fault & Resume | `artifact_storage_failure` (`exec-d9e140eac9`) -> `FAILED` (`compensation_executed=true`) -> `/resume` -> `COMPLETED` + S3 manifest | **PASSED** |
| Route 53 PHZ & Health Check | `api.eaipe-p16.internal` resolved to `10.16.1.14` inside `vpc.primary` (`tcp_443=true`, `s3_gateway=true`, `6` HC observations); **61.26s post-ALARM poll had not yet flipped IP to `10.17.1.155`** | **PARTIAL** |
| AWS FIS Chaos Lifecycle | 3 experiments (`EXPYuPBAjLjTmqnQMx`, `EXPrqoMcjDNkwoq46N` rerun, `EXP25aPAMXCbSkVRTMt`) hit `running` -> stopped via CloudWatch `fis_stop_alarm` (`4` log streams); **4s probe window pre-stop did not capture data-plane drop** | **PARTIAL** |
| Live Claude vs. Ollama Cascade | Enforced flows forwarded cleanly to `ap-south-1` SFN (`202` -> `SUCCEEDED`); `claude` passed raw `clear` (`provider_ready=true`) & failed raw `OPS-2` cycle on `vague`; **live Ollama `llama3.2-sdlc:8k` failed raw Triage on both cases (`provider_ready=false`)** | **MIXED (Honest Gate)** |
| AI Cascade Fault Scenarios | Unavailable `127.0.0.1:19999` (`PROVIDER_UNAVAILABLE`), unavailable -> Claude fallback (`fallback_used=true`, `COMPLETED`), malformed JSON (`MALFORMED_MODEL_RESPONSE`), downstream retries exhausted (`DOWNSTREAM_FAILED`) | **PASSED** |
