# ADR-001: In-Process FastAPI Composition & Selective LocalStack / AWS Sandbox Split

- **Status:** Accepted
- **Phase:** `14-platform-integration`

## Context

Running 13 separate Python microservices + Docker + JVM engines simultaneously on an `8 GB` Mac causes memory thrashing, while rewriting layer logic inside Phase 14 would break single-source-of-truth contracts validated in `01`–`13`.

## Decision

1. **In-Process `PlatformRuntime` via `phase_loader`:** Mount and invoke each phase's exact `create_*_app()` FastAPI routes using `TestClient` instances managed cleanly in `PlatformRuntime`'s context lifecycle.
2. **Preserve `tests/boundary/` without duplication:** Keep `B-01..B-12` and `Gates A–D` in `tests/boundary/`; focus `phases/14-platform-integration/tests/` strictly on unified **Gate E** end-to-end platform flows, cross-layer fault propagation, and integrated recovery.
3. **Retain LocalStack `apigateway,lambda,stepfunctions,dynamodb,sqs,s3,logs`** for infrastructure apply checks while deferring managed Bedrock, Cognito, OpenSearch Serverless, ElastiCache Valkey, GuardDuty, and live Cost Explorer billing to scheduled AWS Sandbox checks.
