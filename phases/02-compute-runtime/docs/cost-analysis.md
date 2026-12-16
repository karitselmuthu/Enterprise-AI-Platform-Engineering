# Cost Analysis — Compute and Runtime

> **Question answered:** What is the operational cost?

## Local Footprint (8 GB RAM Mac)
- **Measured Local Python RSS:** `51.75 MB` (`get_rss_memory_mb()` during 100-task benchmark).
- **Docker Container Cap:** `256 MB` RAM / `0.5 vCPU` (`docker-compose.yaml`).
- **LocalStack Scoped Cap (`ecs,ecr,logs`):** `1024 MB` RAM.

## Estimated AWS Fargate Cost (0.25 vCPU / 0.5 GB Baseline)
- **1 Fargate Task running 24×7 (`us-east-1` ballpark):** ~\$8.80–\$10.50/month (if run continuously), OR **~\$0.014/hour** when spun up ephemerally for sandbox drills and destroyed immediately via `destroy.sh`.
- **Amazon ECR + CloudWatch Logs (7-day retention):** < \$0.50/month for single-image sandbox validation.
