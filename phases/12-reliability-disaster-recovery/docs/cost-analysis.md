# Cost Analysis — Phase 12 (`12-reliability-disaster-recovery`)

| Resource | Local Cost | Est. AWS Sandbox Monthly Baseline |
|---|---|---|
| S3 DR Backup Bucket (KMS + Versioning) | \$0.00 | ~\$0.50 (sandbox MBs + CMK) |
| DynamoDB DR State Table (PITR + KMS) | \$0.00 | < \$1.00 (on-demand PAY_PER_REQUEST) |
| Route53 Health Check | \$0.00 | \$0.50 / check (destroyed cleanly via `destroy.sh`) |
