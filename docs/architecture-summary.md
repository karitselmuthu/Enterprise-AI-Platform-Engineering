# Platform Architecture Summary (Built Layers)

This living summary inside `docs/` tracks the implemented capabilities, ports, primary ADRs, AWS equivalents, and testing guides for each completed phase on `main`.

| Phase | Layer | Port | Key Implementation & ADR | LocalStack / AWS Mapping | Local Testing Guide |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `01` | `01-api-gateway-ingress` | `8001` | FastAPI JWT ingress, RBAC scopes, in-memory rate limiter, correlation middleware, primary/alternate mock backend | API Gateway + Lambda + IAM + Logs | [LOCAL_TESTING.md](../phases/01-api-gateway-ingress/LOCAL_TESTING.md) |
| `02` | `02-compute-runtime` | `8002` | Bounded task runner, `/health` & `/ready` probes, RSS memory guard, `SIGTERM` drain (`ADR-001`) | ECS Fargate + ECR (`scan_on_push`) + CloudWatch | [LOCAL_TESTING.md](../phases/02-compute-runtime/LOCAL_TESTING.md) |
| `03` | `03-workflow-orchestration` | `8003` | ASL state machine (`receive -> validate -> process -> verify -> complete`), bounded retries, timeouts, pause/interrupt/resume (`ADR-001`) | AWS Step Functions + Lambda + CloudWatch Logs (`365d`) | [LOCAL_TESTING.md](../phases/03-workflow-orchestration/LOCAL_TESTING.md) |
| `04` | `04-state-agent-memory` | `8004` | Durable SQLite WAL state + optimistic locking (`409`), tenant isolation (`403`), redacted session memory, TTL & erasure (`ADR-001`) | DynamoDB (PK/SK, PITR, KMS, TTL) + CloudWatch Logs | [LOCAL_TESTING.md](../phases/04-state-agent-memory/LOCAL_TESTING.md) |
| `05` | `05-messaging-events` | `8005` | Publisher, visibility-timeout SQS broker, bounded retries & DLQ replay, consumer `IdempotencyLedger` (`ADR-001`) | SQS Standard + Redrive DLQ (`SSE`) + CloudWatch Logs | [LOCAL_TESTING.md](../phases/05-messaging-events/LOCAL_TESTING.md) |
| `06` | `06-caching-performance` | `8006` | Cache-Aside bounded `OrderedDict` LRU + TTL + single-flight stampede guard wrapping 15 ms origin (`ADR-001`) | ElastiCache Serverless (`Valkey`, AWS Sandbox) + DynamoDB origin + SSM TTL + Logs | [LOCAL_TESTING.md](../phases/06-caching-performance/LOCAL_TESTING.md) |
| `07` | `07-data-ingestion-rag` | `8007` | Document validation/parsing (`txt/md/json`), SHA-256 dedup, raw S3 store, overlapping chunker, 64-dim vector index, ACL filter, citations & `no_answer` (`ADR-001`, `ADR-002`) | S3 (`KMS CMK`, versioned) + CloudWatch Logs + gated OpenSearch + Bedrock Titan Embed (AWS Sandbox) | [LOCAL_TESTING.md](../phases/07-data-ingestion-rag/LOCAL_TESTING.md) |
| `08` | `08-model-inference-routing` | `8008` | Policy-driven router (`fast-lite`, `balanced-std`, `reasoning-pro`), ordered fallback (`429/502/503/504`), USD budget cap (`402`), token accounting & RAG abstention (`ADR-001`, `ADR-002`) | Amazon Bedrock (`Converse`/`Invoke`) + SSM Policy Overrides + IAM + CloudWatch Logs | [LOCAL_TESTING.md](../phases/08-model-inference-routing/LOCAL_TESTING.md) |
| `09` | `09-agent-runtime-tools` | `8009` | Bounded `plan -> validate -> approve_or_execute -> observe` loop, typed synthetic tools, duplicate-call breaker & `AWAITING_APPROVAL` pause (`ADR-001`, `ADR-002`) | Lambda Tool Workers + DynamoDB Sessions (PITR, SSE) + IAM + CloudWatch Logs | [LOCAL_TESTING.md](../phases/09-agent-runtime-tools/LOCAL_TESTING.md) |
| `10` | `10-security-governance` | `8010` | Fail-closed YAML RBAC policy engine, prompt injection filter, PII/token redactor, scoped `/eaipe/phase10` KMS/Secrets boundary & sanitized audit (`ADR-001`, `ADR-002`) | IAM + KMS CMK (rotating) + Secrets Manager + CloudWatch Logs (`365d`) + Bedrock Guardrails (AWS) | [LOCAL_TESTING.md](../phases/10-security-governance/LOCAL_TESTING.md) |

## Cross-Phase Verified Interfaces & Gates

- **Boundaries verified (`tests/boundary/`):** `B-01 (01+02)`, `B-02 (02+03)`, `B-03 (03+04)`, `B-04 (03+05)`, `B-05 (04+05)`, `B-06 (04+06)`, `B-07 (07+08)`, `B-08 (08+09)`, `B-09 (09+10)`
- **Gates verified:** **Gate A (`01–03` Request execution)** · **Gate B (`03–06` Workflow data handling)** · **Gate C (`07–10` AI execution path)**
- Full boundary matrix & contracts: [integration-boundaries.md](integration-boundaries.md) · [interface-contracts.md](../phases/14-platform-integration/docs/interface-contracts.md)
