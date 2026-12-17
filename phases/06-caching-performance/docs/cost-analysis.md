# Cost Analysis — Phase 06 Caching and Performance Optimization

## Local Footprint (8 GB RAM Mac)
- **FastAPI container (`docker-compose.yaml`):** Capped at `256 MB` RAM / `0.5` vCPU (`CACHE_MAX_ENTRIES=256` bounds resident dict size to well under 1 MB of Python objects).
- **LocalStack (`dynamodb,ssm,logs,iam`):** Capped at `1024 MB` when provisioned; zero running cost locally and omitted during pure Python benchmarks.

## AWS Equivalent & FinOps Impact
- **Amazon ElastiCache Serverless (Valkey):** Pay-per-GB-hour stored (~$0.125/GB-hr, minimum 1 GB -> ~$90/month continuous) + ECPU usage ($0.0034 per million ECPUs); destroyable immediately after sandbox tests (`terraform destroy`).
- **DynamoDB Origin Savings:** Achieving a **90.0% cache hit rate** (`40 -> 4` origin calls) cuts read-unit consumption and downstream inference/API work by **~90%**, often offsetting cache infrastructure cost on read-heavy workloads.
- **SSM Standard Parameters & CloudWatch Logs (`365d`):** Negligible (<$0.50/month at sandbox volume).
