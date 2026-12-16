# Scope — Phase 03 (Workflow Orchestration)

## In Scope
- Orchestrating a standalone five-step simulated workflow: `receive -> validate -> process -> verify -> complete`.
- Defining the canonical state machine in Amazon States Language (`workflows/service-request.asl.json`).
- Implementing bounded retries with exponential backoff for transient errors (`TransientTaskError`), immediate failure routing for permanent (`PermanentTaskError`) and malformed output (`MalformedOutputError`) errors, and per-step timeout enforcement (`States.Timeout`).
- Supporting explicit pause/resume (`pause_after_step`, `POST /executions/{id}/resume`), controlled interruption & recovery (`POST /executions/{id}/interrupt`), and cancellation (`POST /executions/{id}/cancel`).
- Recording step checkpoints, execution state, attempt counts, and complete transition history.
- Enforcing idempotent workflow start via `idempotency_key`.
- Terraform IaC and LocalStack compose configuration scoped to `stepfunctions,lambda,logs`.

## Out of Scope
- Cross-phase integration with Phase 01 gateway, Phase 02 compute runtime, or AI SDLC application code (deferred to Phases 14–15).
- Real AWS account deployment beyond sandbox plan/validation templates.
- External databases or persistent distributed message brokers (covered in Phases 04–05).
