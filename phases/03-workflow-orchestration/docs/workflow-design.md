# Workflow Design — Phase 03 (Workflow Orchestration)

## 1. Normal Path (`Receive -> Validate -> Process -> Verify -> Complete`)

Each step receives the current workflow payload plus accumulated checkpoint outputs and transitions deterministically:
1. `Receive`: Validates envelope metadata and normalizes request attributes.
2. `Validate`: Checks tenant/category/business constraints; invalid input raises `PermanentTaskError` (`FAILED`, zero retries).
3. `Process`: Runs primary simulated task logic with optional standby processor failover. Supports transient error retry loops, timeout simulation, malformed output simulation, and explicit pause triggers.
4. `Verify`: Verifies processed output integrity and required summary fields.
5. `Complete`: Finalizes result metadata and transitions the execution to terminal `SUCCEEDED`.

## 2. Retry, Failure, Timeout, Pause & Resume Paths

- **Transient failure (`TransientTaskError`):** Retried up to `max_retries` (`2` by default) with exponential backoff (`retry_delay_seconds * (retry_backoff_rate ** attempt)`). Exhausting retries routes to `FAILED`.
- **Permanent failure / Malformed output:** Immediate transition to `FAILED` without retries (`retry_count == 0` for the failing step).
- **Timeout (`step_timeout_seconds` exceeded):** Step is aborted and transitioned to `TIMED_OUT`.
- **Pause (`pause_after_step`):** Persists the completed step checkpoint, halts before the next step, and marks the execution `PAUSED`.
- **Controlled interrupt (`POST /executions/{id}/interrupt`):** Marks an active/paused execution `INTERRUPTED` at the last durable checkpoint.
- **Resume (`POST /executions/{id}/resume`):** Re-enters strictly at `current_step_index` (next uncompleted step), preserving prior step outputs and never re-running completed work or skipping steps.
