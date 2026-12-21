# Step 01 — Scope (`12-reliability-disaster-recovery`)

- **In Scope:** Primary/secondary failure domain health monitoring, Route53-style traffic failover thresholds, SHA-256 checksummed state/checkpoint backups, corrupt-backup rejection, RTO/RPO validation, controlled failback, and LocalStack (`s3,dynamodb,route53,logs`) Terraform automation.
- **Out of Scope:** Cross-continent AWS KMS multi-region live traffic replay (covered conceptually and via AWS Sandbox checklists).
