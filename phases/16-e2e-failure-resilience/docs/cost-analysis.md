# Cost Analysis — End-to-End Failure and Resilience Validation

> **Question answered:** What is the operational cost?

| AWS Sandbox Service (`ap-south-1`) | Usage Driver | Estimated Monthly Cost (Light QA) | Cleanup Control |
| :--- | :--- | :--- | :--- |
| **KMS CMK** | 1 sandbox key with rotation | ~\$1.00 / month (prorated ~\$0.033/day) | `terraform destroy` (`7d` deletion window) |
| **API Gateway v2 + Lambda** | Pay-per-request, `256 MB`, `reserved_concurrent_executions=5` | < \$0.05 (Free Tier / few invocations) | Zero idle cost; destroyed immediately |
| **Step Functions Standard** | State transitions for ~10 sandbox tests | < \$0.05 (`4,000` free transitions/month) | Destroyed immediately |
| **DynamoDB (`PAY_PER_REQUEST`) + S3** | On-demand writes + 7-day S3 lifecycle | < \$0.10 | `force_destroy = true` + 7d lifecycle |
| **CloudWatch Logs + SQS DLQ + AWS Budgets** | Scoped log events; 1st 2 budgets free | < \$0.10 | Destroyed via Terraform |
| **Total Estimated Burn** | Short QA session + immediate teardown | **< \$1.50 / month** (capped alert at **\$15 USD**) | Verified `0` leftover resources |
