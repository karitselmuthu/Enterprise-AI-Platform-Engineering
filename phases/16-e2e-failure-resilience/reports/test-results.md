# Test Results — 16-e2e-failure-resilience

> **Question answered:** What evidence proves the implementation works?

## 1. Local Automated Suite (`17 passed`, `85%` coverage, `ruff` + DevSecOps Clean)

| Suite | Command | Outcome | Notes |
| :--- | :--- | :---: | :--- |
| Unit | `uv run pytest phases/16-e2e-failure-resilience/tests/unit -v` | **PASSED (4/4)** | Settings, ASL workflow, Lambda worker, `vpc_dns_probe` (`primary`/`secondary`) |
| Integration | `uv run pytest phases/16-e2e-failure-resilience/tests/integration -v` | **PASSED (4/4)** | Baseline SFN flow; Bedrock prompt cycle rule & mock/live fallback contract; raw Ollama gating |
| Negative / Edge Cases | `tests/negative`, `tests/edge_cases` | **PASSED (4/4)** | `403` fault gate, `409` hash conflict, `404` unknown ID, replay `side_effect_count=1`, terminal resume `409` |
| Fault Injection / Failover / Recovery | `tests/failure_injection`, `tests/failover`, `tests/recovery` | **PASSED (3/3)** | All 6 fault scenarios, DDB `503`, retry limit boundary, checkpoint `/resume` |
| Performance / Security | `tests/performance`, `tests/security` | **PASSED (2/2)** | `10` workflows < `2500ms`; `prod` fault lock & log secret redaction |
| **Combined Validation** | `./phases/16-e2e-failure-resilience/scripts/validate.sh` | **PASSED (17/17)** | `ruff check` (`0` errors), `85%` line coverage, `smoke-test.sh` PASS |
| **DevSecOps Scan** | `./scripts/devsecops-scan.sh --phase 16-e2e-failure-resilience` | **CLEAN** | `ruff` PASS, `gitleaks` `0` leaks, `trivy fs/config` `0/0/0`, bare `checkov` `316 passed, 0 failed` (`26` skipped) |

## 2. Phase 16 & Cross-Track AWS Sandbox Test Matrix (Pass / Fail / Not-Run)

| Scenario / Track | Evidence / Observed Result (Sandbox Account) | Status |
| :--- | :--- | :---: |
| Multi-Region Apply & Teardown | `106 added` -> `106 destroyed`; post-destroy scan across `ap-south-1` & `ap-southeast-1` returned `0` active resources (`KMS` 7d `PendingDeletion` only) | **PASSED** |
| Six Core Fault Scenarios (`FI-01..FI-06`) + Fault Gate (`FI-07`) | Transient retry (`2` tries), exhausted retries (`RETRIES_EXHAUSTED`), duplicate replay (`side_effect_count=1`), interrupted `/resume`, S3 fault + compensation (`exec-5efa90be8d`) + `/resume`, `ACCESS_DENIED`, & `403` fault gate | **PASSED** |
| **Route 53 Private DNS (5 States)** | Primary healthy (`10.16.1.115`, `exec-db0b9f869b`) -> Primary unhealthy metric failover (`10.17.1.251` in **`83.72s`**, `exec-c2d2e18983`) -> Both unhealthy (`PRIMARY` `10.16.1.115` fallback) -> Recovery/Failback (`10.16.1.115` in **`0.32s`**) | **PASSED** |
| **AWS FIS (Data-Plane Drops & Alarm Halts)** | `EXPro8YKgBdeRcxVvA` (`tcp_443_reachable=false` during fault -> recovered `true`), `EXPGbXTmBbykopfZcv` (rerun-after-stop), `EXPhik7UB5qFqFPB4W` (subnet S3 probe `15.00s` timeout -> recovered `true`); `4` FIS log streams | **PASSED** |
| **PRR-03 Budget Action + Cleanup Path** | `aws_budgets_budget_action` (`fae8ea00-acb3-4101-8875-451d053fbc74`): provisioner `explicitDeny` on `Create*`; cleanup role `allowed` on `Delete*` | **PASSED** |
| **Phases 04, 05, 08 Live AWS Adapters** | Phase 04 `test_aws_dynamodb_sandbox_roundtrip` (`0.41s`), Phase 05 `test_aws_sqs_sandbox_roundtrip` (`0.32s`), Phase 08 `test_aws_bedrock_sandbox_converse` (`0.55s`, `apac.amazon.nova-micro-v1:0`) | **PASSED** |
| **PRR-01 AI Cascade: Bedrock Claude (Default)** | Added cycle `'Needs detail first'` rule to `build_triage_prompt()` & `call_live_bedrock()` (`global.anthropic.claude-sonnet-4-6`, synthetic data only); live AWS Bedrock blocked by `ResourceNotFoundException` (Anthropic use-case form pending on account) | **OPEN (Account Form Pending)** |
| **PRR-01 AI Cascade: Ollama (Local Dev Only)** | Retained as optional local offline choice (`provider="ollama"`); removed from production readiness dependency | **LOCAL DEV ONLY** |
| **PRR-02 Lambda Concurrency Quota** | Quota `L-B99A9384` = `10.0` vs AWS default `1000.0`; CLI `desired-value 50` rejected (`IllegalArgumentException > 1000.0`); Terraform plan `-var="lambda_reserved_concurrency=2"` passes | **BLOCKED (AWS Support Quota)** |
| **Phase 07 Live OpenSearch Sandbox** | `OpenSearchVectorIndex` contract suite passed (`21 passed`, `93%` cov); live OpenSearch cluster omitted (OpenSearch Serverless ~\$350/mo > \$15 budget) | **NOT-RUN IN AWS (Cost Cap)** |
