# Cost Analysis — Phase 04 (State and Agent Memory Management)

| Mode | Footprint | Estimated Cost | Notes |
| :--- | :--- | :--- | :--- |
| Local Python (`sqlite3` WAL) | Embedded disk file, zero extra daemon RAM | \$0 | Runs comfortably inside 8 GB Mac constraint |
| Docker / Colima (`docker-compose.yaml`) | `256m` RAM / `0.5` CPU cap | \$0 | Container runs as non-root `appuser` |
| LocalStack (`dynamodb,logs,iam`) | `1024m` RAM cap | \$0 | Validates Terraform DynamoDB + IAM contracts |
| AWS DynamoDB (`PAY_PER_REQUEST` + PITR) | On-demand RCU/WCU (~25 GB free tier/month) | ~\$1.25 / million writes | Much lower baseline cost and memory footprint than an always-on RDS DB instance for key-scoped state & memory |
