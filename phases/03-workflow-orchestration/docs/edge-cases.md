# Edge Cases — Phase 03 (Workflow Orchestration)

| Case | Trigger | Observed Behavior |
| :--- | :--- | :--- |
| Duplicate start (`idempotency_key`) | Submitting the same key twice to `POST /executions` | Returns original `ExecutionDetail` with `deduplicated=true`; step count stays at 5 |
| Resuming terminal workflow | Calling `POST /executions/{id}/resume` on `SUCCEEDED` or `CANCELLED` | Rejected cleanly with `409 INVALID_TRANSITION` |
| Capacity saturation | Exceeding `WORKFLOW_MAX_ACTIVE_EXECUTIONS` | Returns `503 CAPACITY_EXCEEDED` instead of unbounded memory growth |
| Empty request payload | Valid envelope schema with `payload: {}` | Fails `ValidateRequest` cleanly with `422 PERMANENT_TASK_ERROR` and `completed_steps=["receive"]` |
| Non-existent execution ID | `GET` or `POST /resume` on unknown ID | Returns `404 EXECUTION_NOT_FOUND` |
