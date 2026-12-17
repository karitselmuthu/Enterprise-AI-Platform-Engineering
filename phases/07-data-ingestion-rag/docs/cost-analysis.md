# Cost Analysis — Phase 07

## Local Footprint (8 GB RAM Mac)
- **FastAPI container (`docker-compose.yaml`):** Capped at `256 MB` RAM / `0.5` vCPU. Avoiding local JVM OpenSearch (~`1.5 GB+` heap) keeps Phase 07 lightweight alongside host IDE tooling.
- **LocalStack (`s3,logs,iam`):** Capped at `1024 MB` when explicitly started for S3/CloudWatch validation.

## AWS Sandbox Equivalent Cost Drivers
- **Amazon S3 + KMS CMK:** ~$1/month KMS key + ~$0.023/GB stored; negligible for small policy corpora.
- **Amazon Bedrock (`titan-embed-text-v2`):** ~$0.02 per million input tokens; chunking + SHA-256 deduplication eliminates repeat embedding charges on unchanged policy files.
- **Amazon OpenSearch (`t3.small.search` sandbox single-node):** ~$26/month continuous -> always tear down immediately via `./scripts/destroy.sh` after sandbox verification.
