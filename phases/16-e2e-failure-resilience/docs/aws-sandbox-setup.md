# Phase 16 — Separate AWS Sandbox Verification (`ap-south-1` + `ap-southeast-1`)

> **Scope:** Multi-region serverless resilience (`ap-south-1` primary + `ap-southeast-1` secondary), 5-state Route 53 Private Hosted Zone (`eaipe-p16.internal`) + VPC DNS probe Lambda, controlled AWS FIS data-plane disruptions (`aws:network:disrupt-vpc-endpoint` & `aws:network:disrupt-connectivity`), `PRR-03` Budget Action + isolated cleanup path, live Phase `04/05/08` AWS integration checks, and live Claude vs. Ollama SDLC cascade checks.

## 1. LocalStack vs. Real AWS Isolation

- **LocalStack (`infrastructure/terraform/main.tf` & `infrastructure/localstack/docker-compose.yml`):** Targets `localhost:4566` (`us-east-1`) when `use_localstack = true`.
- **AWS Sandbox (`infrastructure/aws-sandbox/` & `.env.aws.example`):** Contains zero `endpoints` overrides or `skip_*` flags, deploys across `ap-south-1` (`primary`) and `ap-southeast-1` (`secondary`), and tags every resource with `Project = "eaipe-p16-resilience"`.

## 2. Multi-Region Deploy, Route 53, FIS, PRR-03 & Adapter Verification Record

- **Deploy & Teardown:** `terraform apply` provisioned `106` resources cleanly and `terraform destroy` removed all `106` resources (`0` active VPCs, VPCEs, Lambdas, DDB tables, APIs, SFNs, SQS queues, Route 53 zones/health checks, or FIS templates; KMS CMKs remain in 7-day `PendingDeletion` waiting period).
- **Route 53 Private Hosted Zone Failover (All 5 States Verified with Real Metrics):**
  - *Primary Healthy:* `api.eaipe-p16.internal` -> `["10.16.1.115"]` (`tcp_443_reachable=true`, `s3_gateway_reachable=true`); `ap-south-1` `exec-db0b9f869b` `SUCCEEDED`.
  - *Primary Unhealthy -> Failover:* Publishing `PrimaryEndpointUnhealthy = 1.0` CloudWatch metric datapoints triggered failover to **`["10.17.1.251"]`** (`active_region_target="secondary"`) in **`83.72s`**; `ap-southeast-1` `exec-c2d2e18983` `SUCCEEDED`.
  - *Both Endpoints Unhealthy:* With both `ap-south-1` & `ap-southeast-1` alarms in `ALARM` (`6` health-check observations each), Route 53 returned the `PRIMARY` record (`["10.16.1.115"]`).
  - *Recovery / Failback:* Restoring `0.0` / `OK` returned `api.eaipe-p16.internal` -> `["10.16.1.115"]` in **`0.32s`**.
- **Controlled AWS FIS Data-Plane Drops & Recovery (`ap-south-1`):**
  - `EXPro8YKgBdeRcxVvA` (`aws:network:disrupt-vpc-endpoint` on sandbox-tagged `primary_execute_api` VPCE): after `25s`, `probe_during_fis` captured real packet drop **`tcp_443_reachable=false`** (`"timed out"`); stop alarm halted experiment -> `stopped`; `probe_after_stop` recovered (`tcp_443_reachable=true`, `22.11ms`).
  - `EXPGbXTmBbykopfZcv`: reran as a new experiment ID after `EXPro8YKgBdeRcxVvA` stopped -> `running` -> `stopped`.
  - `EXPhik7UB5qFqFPB4W` (`aws:network:disrupt-connectivity`, `scope="s3"`): after `25s`, Lambda probe inside `primary_private` hit **`Sandbox.Timedout: Task timed out after 15.00 seconds`** blocking S3 API egress; stopped on alarm -> recovered (`s3_gateway_reachable=true`). `4` CloudWatch log streams recorded in `/aws/fis/eaipe-p16-resilience-sandbox`.
- **`PRR-02` Lambda Concurrency Quota Finding:** Both `ap-south-1` and `ap-southeast-1` enforce a new-account cap of `10.0` on `L-B99A9384` (vs `1000.0` AWS default ceiling); `aws service-quotas request-service-quota-increase --desired-value 50` rejected with `IllegalArgumentException (> 1000.0)`, requiring an AWS Support ticket before applying `var.lambda_reserved_concurrency >= 2` (Terraform plan & Checkov validated cleanly with `-var="lambda_reserved_concurrency=2"`).
- **`PRR-03` Budget Action & Protected Cleanup Path:** `aws_budgets_budget_action` (`fae8ea00-acb3-4101-8875-451d053fbc74`) verified: `sandbox_provisioner_role` receives `explicitDeny` on `lambda:CreateFunction`/`dynamodb:CreateTable` while `sandbox_cleanup_role` remains `allowed` for `DeleteFunction`, `DeleteTable`, `DeleteBucket`, and `DeleteVpc`.
- **Phases `04`, `05`, `08` Live AWS Sandbox Integration:** `test_aws_dynamodb_sandbox_roundtrip` (`PASSED`, `0.41s`), `test_aws_sqs_sandbox_roundtrip` (`PASSED`, `0.32s`), and `test_aws_bedrock_sandbox_converse` (`PASSED`, `0.55s` using `apac.amazon.nova-micro-v1:0`) all passed live in `ap-south-1`.
- **Live Claude vs. Ollama AI Cascade + Step Functions:** `claude` passed raw `clear` (`provider_ready=true`), hit 1 raw `OPS-2` cycle violation on `vague`; **live Ollama `llama3.2-sdlc:8k` failed raw Triage checks on both cases (`provider_ready=false`)** while code-owned deterministic ordering allowed enforced payloads to complete `ap-south-1` Step Functions (`SUCCEEDED`).
