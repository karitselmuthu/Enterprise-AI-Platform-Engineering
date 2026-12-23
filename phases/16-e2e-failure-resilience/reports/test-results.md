# Test Results — 16-e2e-failure-resilience

> **Question answered:** What evidence proves the implementation works?

## 1. Local Automated Suite (`16 passed`, `85%` coverage, `ruff` + DevSecOps Clean)

| Suite | Command | Outcome | Notes |
| :--- | :--- | :---: | :--- |
| Unit | `uv run pytest phases/16-e2e-failure-resilience/tests/unit -v` | **PASSED (4/4)** | Settings, ASL workflow, Lambda worker, `vpc_dns_probe` (`primary`/`secondary`) |
| Integration | `uv run pytest phases/16-e2e-failure-resilience/tests/integration -v` | **PASSED (3/3)** | Baseline SFN flow; AI cascade faults & raw Ollama gating |
| Negative / Edge Cases | `tests/negative`, `tests/edge_cases` | **PASSED (4/4)** | `403` fault gate, `409` hash conflict, `404` unknown ID, replay `side_effect_count=1`, terminal resume `409` |
| Fault Injection / Failover / Recovery | `tests/failure_injection`, `tests/failover`, `tests/recovery` | **PASSED (3/3)** | All 6 fault scenarios, DDB `503`, retry limit boundary, checkpoint `/resume` |
| Performance / Security | `tests/performance`, `tests/security` | **PASSED (2/2)** | `10` workflows < `2500ms`; `prod` fault lock & log secret redaction |
| **Combined Validation** | `./phases/16-e2e-failure-resilience/scripts/validate.sh` | **PASSED (16/16)** | `ruff check` (`0` errors), `85%` line coverage, `smoke-test.sh` PASS |
| **DevSecOps Scan** | `./scripts/devsecops-scan.sh --phase 16-e2e-failure-resilience` | **CLEAN** | `ruff` PASS, `gitleaks` `0` leaks, `trivy fs/config` `0/0/0`, bare `checkov` `316 passed, 0 failed` (`26` skipped) |

## 2. Phase 16 & Cross-Track AWS Sandbox Test Matrix (Pass / Fail / Not-Run)

| Scenario / Track | Evidence / Observed Result (Account `902510603662`) | Status |
| :--- | :--- | :---: |
| Multi-Region Apply & Teardown | `106 added` -> `106 destroyed`; post-destroy scan across `ap-south-1` & `ap-southeast-1` returned `0` active resources (`KMS` 7d `PendingDeletion` only) | **PASSED** |
| Six Core Fault Scenarios (`FI-01..FI-06`) + Fault Gate (`FI-07`) | Transient retry (`2` tries), exhausted retries (`RETRIES_EXHAUSTED`), duplicate replay (`side_effect_count=1`), interrupted `/resume`, S3 fault + compensation (`exec-5efa90be8d`) + `/resume`, `ACCESS_DENIED`, & `403` fault gate | **PASSED** |
| **Route 53 Private DNS (5 States)** | Primary healthy (`10.16.1.115`, `exec-db0b9f869b`) -> Primary unhealthy metric failover (`10.17.1.251` in **`83.72s`**, `exec-c2d2e18983`) -> Both unhealthy (`PRIMARY` `10.16.1.115` fallback) -> Recovery/Failback (`10.16.1.115` in **`0.32s`**) | **PASSED** |
| **AWS FIS (Data-Plane Drops & Alarm Halts)** | `EXPro8YKgBdeRcxVvA` (`tcp_443_reachable=false` during fault -> recovered `true`), `EXPGbXTmBbykopfZcv` (rerun-after-stop), `EXPhik7UB5qFqFPB4W` (subnet S3 probe `15.00s` timeout -> recovered `true`); `4` FIS log streams | **PASSED** |
| **PRR-03 Budget Action + Cleanup Path** | `aws_budgets_budget_action` (`fae8ea00-acb3-4101-8875-451d053fbc74`): provisioner `explicitDeny` on `Create*`; cleanup role `allowed` on `Delete*` | **PASSED** |
| **Phases 04, 05, 08 Live AWS Adapters** | Phase 04 `test_aws_dynamodb_sandbox_roundtrip` (`0.41s`), Phase 05 `test_aws_sqs_sandbox_roundtrip` (`0.32s`), Phase 08 `test_aws_bedrock_sandbox_converse` (`0.55s`, `apac.amazon.nova-micro-v1:0`) | **PASSED** |
| **PRR-01 AI Cascade: Claude** | `triage-prioritize-clear` raw **PASS** (`provider_ready=true`), fault fallback/downstream **PASS**, `triage-prioritize-vague` 1 raw cycle violation (`OPS-2`, enforced pass) | **PARTIAL (`vague` raw cycle)** |
| **PRR-01 AI Cascade: Ollama (`llama3.2-sdlc:8k`)** | Failed raw Triage checks on **both** `clear` (`MISSING_ISSUE: SHOP-1`, `INVALID_RANKS`) & `vague` (`MISSING_ISSUE: OPS-4`, `READINESS_VIOLATION`, `CYCLE_VIOLATION`) -> **`provider_ready=false`** | **FAILED (Not Ready)** |
| **PRR-02 Lambda Concurrency Quota** | Quota `L-B99A9384` = `10.0` vs AWS default `1000.0`; CLI `desired-value 50` rejected (`IllegalArgumentException > 1000.0`); Terraform plan `-var="lambda_reserved_concurrency=2"` passes | **BLOCKED (AWS Support Quota)** |
| **Phase 07 Live OpenSearch Sandbox** | `OpenSearchVectorIndex` contract suite passed (`18 passed`, `94%` cov); live OpenSearch cluster omitted (OpenSearch Serverless ~\$350/mo > \$15 budget) | **NOT-RUN IN AWS (Cost Cap)** |
