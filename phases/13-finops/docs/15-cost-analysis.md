# Step 15 — Cost Analysis & Assumptions (`13-finops`)

| Resource | Local Cost | Est. AWS Sandbox Monthly Baseline |
|---|---|---|
| CloudWatch Logs (`365d`, KMS CMK) | \$0.00 | ~\$1.00 (CMK + minimal logs) |
| CloudWatch Metric Alarm (`80%` Utilization) | \$0.00 | \$0.10 / alarm |
| AWS Budgets (`COST`, \$25 Monthly Cap) | \$0.00 | \$0.00 (first 2 budgets free) |
