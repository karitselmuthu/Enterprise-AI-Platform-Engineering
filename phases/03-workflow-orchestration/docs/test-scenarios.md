# Test Scenarios — Phase 03 (Workflow Orchestration)

| Scenario ID | Category | Trigger / Fixture | Expected Outcome |
| :--- | :--- | :--- | :--- |
| WF-S01 | Happy Path | `workflows.jsonl` / `scenarios.json` | 5 steps complete (`SUCCEEDED`) |
| WF-S02 | Transient Recovery | `simulate_transient_failures=2` | Retries 2x inside `process`, recovers (`SUCCEEDED`) |
| WF-S03 | Retry Exhaustion | `simulate_transient_failures=3` | Exhausts `max_retries=2`, fails (`FAILED`, `RETRIES_EXHAUSTED`) |
| WF-S04 | Permanent Error | `simulate_permanent_error=true` | Immediate `FAILED` (`0` retries) |
| WF-S05 | Malformed Output | `simulate_malformed_output=true` | Immediate `FAILED` (`MALFORMED_OUTPUT`) |
| WF-S06 | Step Timeout | `simulate_step_delay_seconds > 1.5` | Transitions to `TIMED_OUT` (`504`) |
| WF-S07 | Pause & Resume | `pause_after_step="validate"` -> `/resume` | Halts at index 2 (`PAUSED`), resumes cleanly to `SUCCEEDED` |
| WF-E01 | Idempotency | Duplicate `idempotency_key` | Returns original execution (`deduplicated=true`) |
| WF-F01 | Standby Failover | `simulate_primary_unavailable=true` | Succeeds via `standby-worker` (`failover_used=true`) |
