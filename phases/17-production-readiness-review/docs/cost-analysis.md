# Cost Analysis — Enterprise Architecture and Production-Readiness Review

> **Question answered:** What is the operational cost?

| AWS Sandbox Service (`ap-south-1`) | Usage Driver | Estimated Monthly Cost | Cleanup Control |
| :--- | :--- | :--- | :--- |
| **KMS CMK** | 1 sandbox governance key | ~\$1.00 / month (prorated ~\$0.033/day) | `terraform destroy` (`7d` deletion window) |
| **CloudWatch Logs, Dashboard & Alarm** | 1 log group (`365d`), 1 dashboard, 1 alarm | < \$0.20 (first 3 dashboards & 10 alarms free) | Destroyed immediately |
| **IAM Auditor Role & Policy** | Role + inline policy | \$0.00 | Destroyed immediately |
| **SNS + AWS Budgets (`$15` Alert)** | 1 topic + 1 budget (`first 2 free`) | \$0.00 | Destroyed immediately |
| **Total Estimated Burn** | Short QA + immediate teardown | **< \$1.25 / month** (`<= $15` cap) | Verified `0` leftover active resources |
