# Design Decisions — End-to-End Platform Integration

> **Question answered:** Why was this architecture and composition pattern selected?

Phase 14 design choices are captured across the following canonical artifacts:

1. **Integration Environment & Service Selection:** [technology-selection.md](technology-selection.md) and [ADR-001-integration-environment.md](adr/ADR-001-integration-environment.md) select an in-process FastAPI `TestClient` composition harness (`PlatformRuntime`) paired with scoped LocalStack Terraform (`apigateway,lambda,stepfunctions,dynamodb,sqs,s3,logs`) while keeping Bedrock, OpenSearch, ElastiCache Serverless, Cognito, and GuardDuty reserved for the AWS Sandbox.
2. **Dynamic Layer Loading Without Code Duplication:** [integration-code-design.md](integration-code-design.md) documents `src/handlers/phase_loader.py`, which loads each phase's existing `application.*` and `config.*` modules cleanly on demand into isolated namespaces without duplicating Phases `01`–`13` business logic or copying `tests/boundary/`.
3. **Contract Preservation Across 13 Layers:** [interface-contracts.md](interface-contracts.md) preserves every phase's validated REST/schema contract verbatim.
