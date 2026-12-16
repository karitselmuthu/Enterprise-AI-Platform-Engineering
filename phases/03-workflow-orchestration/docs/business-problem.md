# Business Problem — Phase 03 (Workflow Orchestration)

## Why We Need This Layer

Individual API requests and single compute containers (Phases 01–02) cannot safely coordinate multi-step work that takes time, fails transiently, exceeds step budgets, or requires an operator/human pause before continuing. Without an orchestration layer:
- Multi-step execution (`receive -> validate -> process -> verify -> complete`) relies on brittle ad-hoc client retries or monolithic handlers.
- A transient failure mid-way forces callers to re-submit the entire workflow, risking duplicate processing or orphaned partial work.
- Long-running or approval-gated work cannot pause cleanly at a known checkpoint and resume without repeating already-completed steps.

## Target Use Case

Coordinate a standalone simulated enterprise service request workflow across five ordered states:

`ReceiveRequest -> ValidateRequest -> ProcessTask -> VerifyOutput -> CompleteWorkflow`

Each workflow execution tracks state transitions, enforces bounded retries and timeouts, preserves per-step checkpoints, supports explicit pause/resume and interruption recovery, and deduplicates duplicate starts via an `idempotency_key`.

## Consumers & Stakeholders

| Stakeholder | Need from Phase 03 |
| :--- | :--- |
| Service callers / upstream ingress | Reliable final status (`SUCCEEDED`, `PAUSED`, `FAILED`, `TIMED_OUT`, `INTERRUPTED`, `CANCELLED`) and idempotent submission |
| Platform engineers | Bounded retries, clear error routing, and inspectable transition history |
| Operations / on-call | Safe pause/resume controls and deterministic recovery without silent step skipping |
