# Phase 16 — Separate AWS Sandbox Verification (`ap-south-1` + `ap-southeast-1`)

> **Scope:** Multi-region serverless resilience (`ap-south-1` primary + `ap-southeast-1` secondary), Route 53 Private Hosted Zone (`eaipe-p16.internal`) + VPC DNS probe Lambda, controlled AWS FIS (`aws:network:disrupt-vpc-endpoint` & `aws:network:disrupt-connectivity`), and live Claude vs. Ollama AI cascade checks against AWS Step Functions, backed by a `$15` USD Budget alert, `7`-day S3 lifecycle cleanup, and `365`-day KMS-encrypted CloudWatch logs.

## 1. LocalStack vs. Real AWS Isolation

- **LocalStack (`infrastructure/terraform/main.tf` & `infrastructure/localstack/docker-compose.yml`):** Targets `localhost:4566` (`us-east-1`, `apigateway,lambda,stepfunctions,dynamodb,s3,logs`) when `use_localstack = true`.
- **AWS Sandbox (`infrastructure/aws-sandbox/` & `.env.aws.example`):** Contains zero `endpoints` overrides or `skip_*` flags, deploys across `ap-south-1` (`primary`) and `ap-southeast-1` (`secondary`), uses active `aws login` session credentials, and isolates all resources with `Project = "eaipe-p16-resilience"` and `FailureInjection = "test-config-only"`.

## 2. Multi-Region Deploy, Drills & Teardown Record

- **Deploy & Teardown:** `terraform apply` provisioned **`93 added`** resources cleanly; immediately after the drills, `terraform destroy` removed all **`93 destroyed`** resources. Direct post-teardown inventory across `ap-south-1`, `ap-southeast-1`, and global Route 53/S3/FIS APIs returned `0` active resources (`KMS` CMKs remain in `PendingDeletion` waiting period as expected).
- **Single-Region `ap-south-1` Baseline & 7 Scenarios:** Verified `POST /resilience/execute` (`202`), `GET /resilience/executions/{id}` (`200`), `POST /resilience/executions/{id}/resume` (`202`), duplicate replay (`side_effect_count=1`), transient retry (`attempts=2`), exhausted retries (`RETRIES_EXHAUSTED`), interrupted checkpoint + resume, S3 failure compensation (`FAILED`, `compensation_executed=true`) + `/resume` (`COMPLETED`, `exec-d9e140eac9`), and fail-closed `ACCESS_DENIED`.
- **Multi-Region & Route 53 Private Hosted Zone (`eaipe-p16.internal`):**
  - Executed healthy baseline in `ap-south-1` (`exec-3ba3a8f4cf`, SFN `SUCCEEDED`, S3 KMS manifest) and `ap-southeast-1` (`exec-717bbe5dfd`, SFN `SUCCEEDED`, S3 KMS manifest).
  - Pre-alarm VPC probe (`eaipe-p16-resilience-dns-probe-sandbox`) resolved `api.eaipe-p16.internal` -> `["10.16.1.14"]` (`primary_private_ip`), `tcp_443_reachable=true`, `s3_gateway_reachable=true`. Route 53 `CLOUDWATCH_METRIC` health check reported `6` active checker observations.
  - **Observed Propagation Limit:** Setting `eaipe-p16-resilience-primary-health-alarm-sandbox` to `ALARM` and polling for `61.26s` (`20 x 3s`) still resolved `10.16.1.14`; actual DNS record IP changeover to `10.17.1.155` requires longer than `61s` for Route 53 alarm evaluation + resolver TTL propagation and was not observed inside that window.
- **Controlled AWS FIS Experiments (`ap-south-1`):**
  - `EXPYuPBAjLjTmqnQMx` (`aws:network:disrupt-vpc-endpoint` on sandbox-tagged `primary_execute_api` VPCE) -> `running` -> breached `fis_stop_alarm` -> `stopped` (`"Experiment halted by stop condition."`).
  - `EXPrqoMcjDNkwoq46N` (rerun as a new experiment after `EXPYuPBAjLjTmqnQMx` stopped) -> `running` -> `stopped`.
  - `EXP25aPAMXCbSkVRTMt` (`aws:network:disrupt-connectivity`, `scope="s3"`, sandbox-tagged primary subnets) -> `running` -> `stopped`.
  - `4` FIS log streams captured in `/aws/fis/eaipe-p16-resilience-sandbox`. Note: in the `4s` post-start probe window before triggering stop alarms, EC2 data-plane SG/NACL propagation had not yet dropped TCP 443 / S3 probe packets (`true`).
- **Live AI Cascade + AWS Step Functions (`Claude` vs. `Ollama`):**
  - All 4 enforced SDLC triage flows (`clear` + `vague` for Claude and Ollama) forwarded to `ap-south-1` Step Functions and completed (`http=202`, `sfn=SUCCEEDED`).
  - `claude-cli-default` passed raw triage checks on `triage-prioritize-clear` (`provider_ready=true`), but had 1 raw `CYCLE_VIOLATION` on `triage-prioritize-vague` (`OPS-2`).
  - `llama3.2-sdlc:8k` **failed raw triage checks on both cases** (`MISSING_ISSUE: SHOP-1` / `INVALID_RANKS` on `clear`; 6 violations on `vague`) -> **`provider_ready=false` (Ollama NOT ready without code enforcement)**.
