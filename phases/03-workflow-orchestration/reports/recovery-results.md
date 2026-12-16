# Recovery Results — Phase 03 (Workflow Orchestration)

| Recovery Scenario | Observed Behavior | Evidence |
| :--- | :--- | :--- |
| Pause after `validate` -> `resume` | Halted at index `2` (`PAUSED`); resumed cleanly through `process -> verify -> complete` to `SUCCEEDED` with every `STEP_STARTED` executed once | `test_pause_and_resume_executes_each_step_once_without_skipping` |
| Mid-run interrupt -> `resume` | `INTERRUPTED` preserved checkpoint at `receive`; `/resume` completed remaining steps without re-running `receive` | `test_interrupt_and_resume_plus_cancel_path` |
| Standby processor failover | Primary unavailable routed `ProcessTask` to `standby-worker` (`failover_used=true`) and succeeded | `test_process_step_fails_over_to_standby_worker` |
| Explicit cancellation | Transitioned paused workflow to terminal `CANCELLED`; subsequent `/resume` returned `409 INVALID_TRANSITION` | `test_interrupt_and_resume_plus_cancel_path` |
