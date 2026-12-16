# Functional Requirements — Phase 03 (Workflow Orchestration)

| Requirement ID | Requirement | Acceptance Condition |
| :--- | :--- | :--- |
| FR-001 | Start multi-step workflow execution | `POST /executions` validates input and runs `receive -> validate -> process -> verify -> complete` |
| FR-002 | Bounded retries on transient failures | Transient errors retry up to `max_retries` and succeed if a retry attempt clears within budget |
| FR-003 | Permanent error and malformed output routing | `PermanentTaskError` and `MalformedOutputError` route immediately to `FAILED` with zero retries |
| FR-004 | Step timeout enforcement | Steps exceeding `step_timeout_seconds` abort and transition to `TIMED_OUT` |
| FR-005 | Checkpoint and pause support | Setting `pause_after_step` halts cleanly in `PAUSED` after recording that step's checkpoint |
| FR-006 | Safe resume from checkpoint | `POST /executions/{id}/resume` resumes `PAUSED` or `INTERRUPTED` executions at the next step without skipping or duplicating completed steps |
| FR-007 | Controlled interruption and cancellation | `/interrupt` records `INTERRUPTED` state; `/cancel` transitions paused/interrupted workflows to `CANCELLED` |
| FR-008 | Full transition history inspection | `GET /executions/{id}` returns status, current checkpoint, attempt counts, and ordered transition events |
| FR-009 | Idempotent start requests | Reusing an `idempotency_key` returns the existing execution (`deduplicated: true`) without re-running steps |
| FR-010 | Primary/standby task handler failover | When primary task processor is unavailable and failover is enabled, `process` fails over cleanly to standby |
| FR-011 | Health and readiness probes | `GET /health` reports liveness; `GET /ready` returns `200` when ready or `503` when store/processors unavailable |
| FR-012 | Canonical ASL + LocalStack compatibility | `workflows/service-request.asl.json` parses cleanly and maps to Terraform `aws_sfn_state_machine` |
