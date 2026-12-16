# Design Decisions — Phase 03 (Workflow Orchestration)

Phase 03 combines a declarative Amazon States Language (ASL) definition (`workflows/service-request.asl.json`) with a local deterministic FastAPI/Python orchestration engine and a Terraform + LocalStack (`stepfunctions,lambda,logs`) deployment path.

See [adr/ADR-001-orchestration-engine.md](adr/ADR-001-orchestration-engine.md) and [technology-selection.md](technology-selection.md) for evaluated alternatives and trade-offs.
