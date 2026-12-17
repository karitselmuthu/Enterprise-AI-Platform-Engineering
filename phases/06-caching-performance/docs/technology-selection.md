# Technology Selection — Phase 06 (Caching and Performance Optimization)

## Verifying the Scaffold's LocalStack Services (`dynamodb,ssm,logs`)

The Phase 06 README lists `dynamodb, ssm, logs` for LocalStack. During Step 06 evaluation, we verified that **neither DynamoDB nor SSM Parameter Store should be treated as an application cache**:
- **DynamoDB** is a durable NoSQL database (already selected for state in Phase 04), not an in-memory sub-millisecond cache (managed DAX is a DynamoDB accelerator, not available in LocalStack Community).
- **SSM Parameter Store** is a low-RPS configuration store with small parameter size/throughput limits and no LRU/eviction cache semantics.
- **Amazon ElastiCache (Redis/Valkey)** is the proper managed AWS cache service, **and is not included in LocalStack Community (`localstack:3.8`)**.

## Selected Strategy

| Role | Local Implementation (8 GB Mac) | LocalStack (`dynamodb,ssm,logs`) Role | AWS Sandbox Target |
| :--- | :--- | :--- | :--- |
| **Application Cache** | Bounded in-process `OrderedDict` LRU + TTL + single-flight cache (`cache_service.py`) | Mocked/validated locally in Python (`docker` optional `redis:7-alpine`) | **Amazon ElastiCache Serverless (Valkey/Redis)** |
| **Slow Origin Backing Store** | Deterministic simulated origin (`workload.py`, `15 ms` default delay) | `dynamodb` origin table | DynamoDB origin store |
| **Cache Config & Telemetry** | `config/performance-targets.yaml` + `GET /metrics` | `ssm` TTL parameter + `logs` | SSM Parameter Store + CloudWatch Logs |

See [adr/ADR-001-cache-choice.md](adr/ADR-001-cache-choice.md).
