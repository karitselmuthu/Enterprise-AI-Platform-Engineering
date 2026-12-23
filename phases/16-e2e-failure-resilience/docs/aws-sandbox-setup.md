# Phase 16 — Separate AWS Sandbox Verification (`ap-south-1`)

> **Scope:** API Gateway HTTP API v2 (`AWS_IAM` SigV4) -> Lambda -> Step Functions Standard -> DynamoDB / S3 / CloudWatch Logs in `ap-south-1` (Mumbai), `$15` AWS Budget alert, `7`-day S3 artifact lifecycle, `365`-day KMS-encrypted CloudWatch log retention. Multi-region DNS failover and AWS Fault Injection Service (FIS) remain deferred.

## 1. LocalStack vs. Real AWS Isolation

- **LocalStack (`infrastructure/terraform/main.tf` & `infrastructure/localstack/docker-compose.yml`):** Targets `localhost:4566` (`us-east-1`, `apigateway,lambda,stepfunctions,dynamodb,s3,logs`) when `use_localstack = true`.
- **AWS Sandbox (`infrastructure/aws-sandbox/` & `.env.aws.example`):** Contains zero `endpoints` overrides or `skip_*` flags, pins `aws_region = "ap-south-1"`, uses active `aws login` session credentials, and isolates all sandbox resources with `Project = "eaipe-p16-resilience"` and `FailureInjection = "test-config-only"`.

## 2. Controlled AWS Sandbox Execution Record (`ap-south-1`)

- **Deploy & Teardown:** `terraform apply` provisioned **`28 added`** resources cleanly; after verification, `terraform destroy` removed all **`28 destroyed`** resources with zero leftovers.
- **API Gateway Endpoint & Lambda:** Verified `GET /health` (`200`), `POST /resilience/execute` (`202`), `GET /resilience/executions/{execution_id}` (`200`), and `POST /resilience/executions/{execution_id}/resume` (`202`) using SigV4 IAM auth.
- **Focused Live Scenarios Observed:**
  - `baseline_happy_path`: `SUCCEEDED` -> DynamoDB `COMPLETED`, S3 `aws:kms` SSE (`manifest.json`).
  - `duplicate_request`: HTTP `200`, `idempotent_replay=true`, `side_effect_count=1`, zero duplicate Step Functions runs.
  - `transient_task_error`: Real Step Functions `Retry` recovered on attempt `2` (`SUCCEEDED`, `recovered_via_retry=true`).
  - `exhausted_retries`: Exhausted `Retry` (`attempts=3`) -> `FailRetriesExhausted` -> Step Functions `FAILED` (`RETRIES_EXHAUSTED`), `artifact_written=false`.
  - `interrupted_execution_and_resume`: Stopped at `INTERRUPTED` checkpoint -> `/resume` transitioned to `SUCCEEDED` / `COMPLETED` (`resumed_from_checkpoint=true`, `side_effect_count=1`).
  - `artifact_storage_failure_and_resume`: Caught to `CompensateAndFail` (`FAILED`, `compensation_executed=true`) -> `/resume` completed S3 artifact persistence (`COMPLETED`).
  - `denied_access`: Immediate `Catch` -> `FailAccessDenied` (`FAILED`, `ACCESS_DENIED`), zero S3 artifacts.
- **Controls & Logs Verified:**
  - DynamoDB table `eaipe-p16-resilience-state-sandbox` `ACTIVE` (`PITR` + KMS + TTL).
  - S3 lifecycle rule `expire-temporary-resilience-artifacts` (`Days: 7`).
  - AWS Budget `eaipe-p16-resilience-monthly-alert-sandbox` (`15.0 USD`).
  - CloudWatch log streams observed in `/aws/lambda/eaipe-p16-resilience-worker-sandbox` (`2` streams), `/aws/vendedlogs/states/eaipe-p16-resilience-sandbox` (`1` stream), and `/aws/apigateway/eaipe-p16-resilience-sandbox` (`1` stream).
