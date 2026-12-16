# ADR-001: Hybrid ASL + Local Orchestration Engine for Phase 03

## Status
Accepted

## Context
Phase 03 targets AWS Step Functions (`stepfunctions,lambda,logs`) while needing deterministic local unit/failure-injection/recovery testing and low memory consumption on an 8 GB RAM Mac.

## Decision
Author a canonical Amazon States Language definition (`workflows/service-request.asl.json`) deployed via Terraform to LocalStack/AWS, paired with an in-process Python orchestration engine (`WorkflowOrchestrator`) behind a FastAPI control plane (`:8003`) and a `StepFunctionsAdapter` for `boto3` integration.

## Alternatives Considered
1. **LocalStack Step Functions only:** Requires Docker + LocalStack running even for fast unit tests and slows failure/pause introspection.
2. **External Celery/Airflow/Temporal cluster:** Heavyweight multi-container RAM footprint exceeding 8 GB Mac budget for a single independent phase.

## Consequences
- **Positive:** Fast sub-second local test execution, deterministic fault/timeout/pause simulation, and direct ASL portability to Terraform & LocalStack.
- **Trade-off:** The local `ExecutionStore` is in-memory and resets on process restart (durable external DB storage is deferred to Phase 04).
