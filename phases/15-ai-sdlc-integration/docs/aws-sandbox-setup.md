# Phase 15 — Separate AWS Sandbox Configuration (`ap-south-1`)

> **Scope:** Mock provider (`mock`), software-only failure injection, **AWS Fault Injection Service (FIS) out of scope**, 7-day temporary artifact retention, USD 15 monthly budget alert, live `AI_SDLC_Setup` & Ollama deferred.

## 1. LocalStack-Specific Settings Identified in Current Phase 15

| File | LocalStack-Specific Setting | Isolation Strategy |
| :--- | :--- | :--- |
| `phases/15-ai-sdlc-integration/.env.example` | `AWS_DEFAULT_REGION=us-east-1`, `LOCALSTACK_ENDPOINT=http://localhost:4566` | Kept for LocalStack; created separate `.env.aws.example` pinned to `ap-south-1` and `USE_LOCALSTACK=false` |
| `infrastructure/localstack/docker-compose.yml` | `SERVICES=codebuild,s3,iam,logs`, `AWS_DEFAULT_REGION=us-east-1`, port `4566` | Used only when `PLATFORM_ENV=localstack` |
| `infrastructure/terraform/{main,variables}.tf` | `use_localstack = true`, `localstack_endpoint = "http://localhost:4566"`, `aws_region = "us-east-1"`, `skip_* = true`, `dynamic "endpoints"` targeting `4566`, non-account-scoped bucket name | Kept intact for CI & LocalStack; created separate endpoint-free **`infrastructure/aws-sandbox/`** so AWS runs can never resolve to `localhost:4566` |
| `scripts/{setup,deploy,destroy}.sh` | `-var="use_localstack=true"` & LocalStack compose calls | Preserved for LocalStack lifecycle; AWS Sandbox uses `infrastructure/aws-sandbox/` directly |
| `src/config/settings.py` & `src/handlers/localstack_clients.py` | `use_localstack = False`, `localstack_endpoint = "http://localhost:4566"`, `aws_region = "us-east-1"` defaults, fallback LocalStack dev keys | Override via `.env.aws.example` (`USE_LOCALSTACK=false`, `AWS_DEFAULT_REGION=ap-south-1`) or standard AWS SDK profile when targeting AWS |

## 2. `$15` AWS Budget Alert (`aws_budgets_budget`) — What It Can & Cannot Stop

- **Configuration (`infrastructure/aws-sandbox/main.tf`):**
  - Account-level monthly cost budget capped at **USD 15** (`time_unit = "MONTHLY"`).
  - Emits SNS alerts (encrypted via CMK) plus optional `budget_alert_emails` at **80% ACTUAL ($12.00)** and **100% FORECASTED ($15.00)**.
- **What it CAN do:**
  - Notify operators promptly via SNS / email as spend approaches or is forecasted to exceed \$15/month.
- **What it CANNOT stop:**
  - **Advisory alerts do not enforce a hard kill switch.** Because AWS Billing/Budgets telemetry lags by several hours and notifications alone do not attach automatic IAM deny/stop actions, crossing \$15 will **not** automatically halt running CodeBuild jobs, delete S3 objects/versions, or terminate KMS keys (\$1/month fixed rate). Hard cost control relies on `build_timeout = 10` minutes, the **7-day S3 lifecycle rule**, manual cleanup (`terraform destroy`), and zero idle compute.

## 3. Estimated Monthly Cost Assumptions (`ap-south-1` Sandbox, Light QA)

| Resource | Pricing / Config Driver | Est. Monthly Cost |
| :--- | :--- | :--- |
| `aws_kms_key.sdlc_sandbox_cmk` | Customer-managed key + automatic rotation | **~\$1.00 / month** (prorated ~\$0.033/day while active) |
| `aws_s3_bucket.sdlc_artifacts` | 7-day current/noncurrent lifecycle + Bucket Key | **< \$0.10 / month** for synthetic manifests (< 10 MB) |
| `aws_codebuild_project.gate_f_build` | `BUILD_GENERAL1_SMALL`, 10-min cap (`$0.005/min`), \$0 idle | **~\$0.05 / run** (< \$0.50 for 10 validation runs) |
| `aws_cloudwatch_log_group.sdlc_logs` | Minimal mock build logs | **< \$0.25 / month** |
| `aws_sns_topic` + `aws_budgets_budget` | First 2 budgets free; < 100 SNS alerts | **\$0.00 / month** |
| **Total estimated sandbox burn** | If left active briefly for QA & destroyed promptly | **~\$1.50–\$2.00 / month** (well below **\$15** alert) |

## 4. Controlled AWS Sandbox Verification Record (`ap-south-1`)

- **Terraform Plan & Apply:** `Plan: 13 to add, 0 to change, 0 to destroy` -> `Apply complete! Resources: 13 added, 0 changed, 0 destroyed` using `hashicorp/aws v6.75.0` and `aws login`.
- **S3 Artifact Storage & Lifecycle:** `aws s3api put-object` verified `ServerSideEncryption: aws:kms` and `BucketKeyEnabled: true`; `get-bucket-lifecycle-configuration` verified rule `expire-temporary-sdlc-artifacts` (`Enabled`, `Expiration.Days = 7`, `NoncurrentDays = 7`).
- **CodeBuild & CloudWatch Logs:** Mock build `eaipe-p15-sdlc-gate-f-sandbox` completed `buildStatus = SUCCEEDED` (`currentPhase = COMPLETED`) and wrote its log stream to `/aws/eaipe/eaipe-p15-sdlc-sandbox` (`ap-south-1`).
- **USD 15 Budget Alert:** `aws budgets describe-budget` verified `eaipe-p15-sdlc-monthly-alert-sandbox` (`15.0 USD`).
- **Immediate Cleanup:** `terraform destroy` completed cleanly (**`Destroy complete! Resources: 13 destroyed`**; KMS CMK scheduled for 7-day deletion window with zero ongoing fee). Live `AI_SDLC_Setup` & Ollama remain deferred.
