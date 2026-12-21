# Architecture — End-to-End Platform Integration (`Gate E`)

> **Question answered:** How does the unified platform operate across Gates A–E?

![Phase 14 Gate E Topology & Environment Boundary](diagrams/gate-e-topology.svg)

*Source: [gate-e-topology.html](diagrams/gate-e-topology.html)*

## Gate E Execution Planes

1. **Ingress, Execution & Workflow Plane (`01 -> 03 -> 02`):** Validates JWT & quotas (`01`), drives checkpointed workflow steps (`03`), and dispatches compute workloads (`02`) preserving `X-Correlation-ID`.
2. **State, Async Messaging & Caching Plane (`04 <-> 05 <-> 06`):** Guarantees idempotent message outcomes (`05`), optimistic versioned persistence (`04`), and explicit cache invalidation/refresh (`06`).
3. **Knowledge, Inference, Agent & Security Plane (`07 -> 08 -> 09 <-> 10`):** Enforces prompt guardrails & RBAC (`10`) before ACL-filtered RAG retrieval (`07`), policy-routed inference (`08`), and loop-bounded synthetic tool execution (`09`), followed by output PII/secret sanitization (`10`).
4. **Platform Operations Plane (`11`, `12`, `13`):** Captures redacted correlated spans & evaluation scores (`11`), validates regional failover/checksum recovery (`12`), and attributes token + compute usage to tenant budgets (`13`).

## LocalStack vs. AWS Sandbox Decision (Step 01 Resolution)

`infrastructure/localstack/docker-compose.yml` configures `SERVICES=apigateway,lambda,stepfunctions,dynamodb,sqs,s3,logs` (`mem_limit: 1024m`).

| Layer / Service | Local Gate E Suite | LocalStack OSS (`3.8`) | AWS Sandbox Only (Deferred / Scheduled) |
| :--- | :--- | :--- | :--- |
| Gateway, Compute, Workflow, State, Msg, Storage (`01`–`05`, `07` S3) | **In-process FastAPI + `phase_loader`** (primary CI Gate E) | `apigateway, lambda, stepfunctions, dynamodb, sqs, s3, logs` (plus Phase 10 `iam, kms, secretsmanager` if started) | Cognito JWT authorizer, real APIGW throttling, ECS Fargate CWPP (`GuardDuty`) |
| Caching (`06`), Vector Engine (`07`), Model Inference (`08`) | **Mock / Deterministic Adapters** (`memory-lru`, `DeterministicEmbedder`, `MockModelProvider`) | **Not supported / too heavy for 8 GB Mac** (no ElastiCache OSS, no Bedrock OSS, heavy JVM OpenSearch) | ElastiCache Serverless (`Valkey`), OpenSearch Serverless, Amazon Bedrock (`Converse`), Bedrock Guardrails |
| Observability (`11`), DR (`12`), FinOps (`13`) | **In-process Services** (`TelemetryService`, `RecoveryController`, synthetic `CostService`) | `logs, cloudwatch, s3, dynamodb, route53` (partial) | Live X-Ray analytics, multi-region Route53 DNS + DynamoDB Global Tables, Cost Explorer (`ce`) & AWS Budgets |

**Resolution:** Phase 14's listed LocalStack services (`apigateway,lambda,stepfunctions,dynamodb,sqs,s3,logs`) are **sufficient** for core AWS resource/IAM/persistence validation locally without exceeding our 8 GB Mac RAM cap (`1024m`), while Gate E runs end-to-end functional integration primarily in-process via `phase_loader` and **reserves Bedrock, Cognito, ElastiCache Serverless, OpenSearch, GuardDuty CWPP, multi-region Route53 DNS, and live Cost Explorer billing exclusively for scheduled AWS Sandbox validation**.
