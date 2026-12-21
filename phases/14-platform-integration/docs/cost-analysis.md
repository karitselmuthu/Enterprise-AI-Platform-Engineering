# Cost Analysis — End-to-End Platform Integration (`14-platform-integration`)

> **Question answered:** What is the operational cost locally and in AWS?

## 1. Local Mac (8 GB RAM) Execution Footprint

| Component | Memory Cap / Usage | Cost | Notes |
| :--- | :--- | :--- | :--- |
| Gate E Composition Harness (`PlatformRuntime`, Phases `01`–`13` in-process) | `< 512 MB` RAM / `0.75` CPU (`docker-compose.yaml`) | **\$0.00** | Uses in-memory SQLite WAL (`04`), in-process queue (`05`), LRU (`06`), deterministic embedder (`07`), mock LLM (`08`) |
| Optional LocalStack OSS (`3.8`) (`apigateway,lambda,stepfunctions,dynamodb,sqs,s3,logs`) | `1024 MB` cap | **\$0.00** | Only started during explicit Terraform/LocalStack verification (`setup.sh` / `destroy.sh`) |

## 2. Scoped Phase 14 Terraform Baseline (`infrastructure/terraform/main.tf`)

| AWS Resource | Configuration | Estimated Sandbox Monthly Cost (Idle / Light QA) | Cost Controls |
| :--- | :--- | :--- | :--- |
| `aws_kms_key.integration_cmk` | Rotating customer-managed key (`7d` deletion window) | ~\$1.00 / key-month | Shared across CloudWatch Logs, S3 bucket, DynamoDB table |
| `aws_cloudwatch_log_group.integration_logs` | `365`-day KMS-encrypted retention | ~\$0.50–\$2.00 | Minimal Gate E log volume during sandbox validation |
| `aws_s3_bucket.integration_artifacts` | Versioning + SSE-KMS (`bucket_key_enabled = true`) + public block | < \$0.10 | `bucket_key_enabled` trims KMS `GenerateDataKey` calls by >90% |
| `aws_sqs_queue.integration_events` | SSE-SQS (`sqs_managed_sse_enabled = true`) | \$0.00 (Free Tier < 1M req) | Avoids KMS per-message key fees for transient events |
| `aws_dynamodb_table.integration_state` | `PAY_PER_REQUEST`, PITR + KMS | ~\$0.25–\$1.00 | Pay-per-request avoids fixed provisioned RCU/WCU idle spend |

## 3. End-to-End Request AI + Compute Attribution (`Phase 13` Output)

- Each Gate E request passes real token counts from Phase `08` (`prompt_tokens`, `completion_tokens`) and tool execution duration (`compute_seconds = 0.5 * tool_calls_executed`) into Phase `13` (`POST /finops/usage`).
- Under local smoke/integration runs (`balanced-std`), a full `13`-layer Gate E pass records ~85 total tokens and fractional compute spend (`total_cost_usd > 0.0`) tagged strictly with `tenant_id`, `workload`, and `environment`.
- Full production AWS Sandbox costs (ECS Fargate tasks, Amazon Bedrock tokens, OpenSearch OCU, ElastiCache Serverless) are governed per-layer in Phases `02`–`13` cost analyses and torn down cleanly after sandbox runs.
