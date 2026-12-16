# Code Design — Phase 03 (Workflow Orchestration)

## Module Interactions
1. `config/settings.py` loads `config/workflow-targets.yaml` + `WORKFLOW_*` overrides and raises `WorkflowConfigError` on invalid values.
2. `application/models.py` validates API payloads (`StartExecutionRequest`, `ResumeExecutionRequest`) and shapes `ExecutionRecord`, `ExecutionDetail`, and `StateTransitionEvent`.
3. `handlers/state_store.py` persists execution records, completed step checkpoints, per-execution retry counters, history events, and `idempotency_key` deduplication mappings.
4. `handlers/task_handlers.py` executes each named step deterministically, supporting injected transient errors, permanent errors, malformed outputs, delays/timeouts, and standby processor failover.
5. `handlers/orchestrator.py` coordinates step progression (`receive -> validate -> process -> verify -> complete`), enforces step timeouts and retry budgets, pauses cleanly when `pause_after_step` is set, and resumes strictly from `next_step_index`.
6. `application/router.py` exposes FastAPI routes with Swagger summaries and side-effect notes for `/executions`, `/resume`, `/interrupt`, `/cancel`, `/health`, and `/ready`.

See [workflow-state-contract.md](workflow-state-contract.md) and [development-sequence.md](development-sequence.md) for the state contract and build order.
