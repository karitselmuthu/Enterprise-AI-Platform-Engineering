# Recovery Runbook — Phase 03 (Workflow Orchestration)

1. **Inspect Stuck / Paused / Interrupted Executions:**
   - Call `GET /executions` to locate `PAUSED` or `INTERRUPTED` IDs and check `next_step_index`.
   - Call `GET /executions/{execution_id}` to review `completed_steps`, `retry_counts`, and transition history.
2. **Resume Cleanly from Checkpoint:**
   - Call `POST /executions/{execution_id}/resume` with `{"clear_pause": true}` (and optional `override_transient_failures: 0` / `override_step_delay_seconds: 0.0` if remediating a previously bad input).
   - Verify `completed_steps` ends with `["receive", "validate", "process", "verify", "complete"]` and `STEP_STARTED` history shows zero duplicate runs of completed steps.
3. **Cancel Unrecoverable Active Executions:**
   - Call `POST /executions/{execution_id}/cancel` to move `PAUSED`/`INTERRUPTED` executions cleanly to terminal `CANCELLED` and release `max_active_executions` capacity.
4. **Restore Configuration / Container:**
   - Correct invalid `WORKFLOW_*` overrides, restart via `./phases/03-workflow-orchestration/scripts/run-local.sh` or `run-docker.sh`, and verify `/ready` returns `200`.
