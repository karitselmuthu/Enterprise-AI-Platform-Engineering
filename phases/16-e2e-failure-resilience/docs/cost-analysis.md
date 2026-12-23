# Cost Analysis — End-to-End Failure and Resilience Validation

> **Question answered:** What is the operational cost?

## 1. Two-Region + Route 53 + FIS + Adapter Sandbox Cost Estimate

| AWS Sandbox Service (`ap-south-1` + `ap-southeast-1`) | Usage Driver | Estimated Cost (Ephemeral QA Session) | Cleanup Control |
| :--- | :--- | :--- | :--- |
| **KMS CMKs (`2` regions)** | 1 key in `ap-south-1` + 1 key in `ap-southeast-1` | ~\$1.00/key/month prorated (~35 min run < \$0.01) | `terraform destroy` (`7d` deletion window) |
| **Interface VPC Endpoints (`2` `execute-api`) + S3 Gateway** | 2 interface ENIs across 2 regions during < 40m window | ~\$0.01/hr/endpoint -> < \$0.02 total | Destroyed immediately (`terraform destroy`) |
| **Route 53 PHZ + Dual CloudWatch Health Checks** | 1 PHZ (\$0.50/mo) + 2 metric HCs (~$1.00/mo prorated) | < \$0.55 session cost | Destroyed immediately (`route53_zone` + HCs removed) |
| **AWS FIS (`3` `PT2M` experiments) + CW Alarms/Logs** | VPC endpoint & subnet NACL chaos runs + FIS log streams | < \$0.35 session cost | Halted by alarm; templates destroyed cleanly |
| **API Gateway v2, Lambda, SFN, DynamoDB (`P16`+`P04`), SQS (`P05`), S3** | Pay-per-request / few test runs (< $0.05) + `7d` S3 lifecycle | < \$0.10 total | Destroyed immediately (`106 destroyed`) |
| **Amazon Bedrock (`apac.amazon.nova-micro-v1:0`) & Local Ollama** | Single short Converse call (< $0.001) + local GPU (`$0.00`) | < \$0.50 (incl. Claude CLI calls) | Token-capped (`max_tokens=32`) |
| **Total Estimated Burn** | Full multi-region DR/FIS/AI QA + immediate teardown | **< \$2.00 session** (monthly cap alert at **\$15 USD**) | Verified `0` active resources after destroy |

## 2. `PRR-03` Budget Action & KMS Pending Deletion Decision

- **Budget Action Scope & Cleanup Immunity:** [budget_adapter_sandbox.tf](file:///Users/karthikeyan/Documents/Learning/Projects/Enterprise%20AI%20Platform%20Engineering/phases/16-e2e-failure-resilience/infrastructure/aws-sandbox/budget_adapter_sandbox.tf) attaches `aws_budgets_budget_action` (`APPLY_IAM_POLICY`, `100% ACTUAL`) targeting `sandbox_provisioner_role` ONLY (`Deny` `Create*/RunInstances`), while keeping `sandbox_cleanup_role` completely exempt so `terraform destroy` can always delete resources. Billing lag means short bursts still require immediate `terraform destroy` + resource inventory verification.
- **KMS Pending Deletion Policy Decision:** Scheduled KMS CMK deletion (`deletion_window_in_days = 7`, the AWS minimum non-immediate window) incurs **$0.00 ongoing charge** during `PendingDeletion` and is explicitly accepted as **compliant with end-of-day sandbox cleanup**.
- **Phase 07 OpenSearch Cost Guard:** Live AWS OpenSearch Serverless (~2 OCU floor ~\$350/mo) is intentionally excluded under the \$15 USD sandbox ceiling; `OpenSearchVectorIndex` is validated via deterministic SigV4 contract tests.

