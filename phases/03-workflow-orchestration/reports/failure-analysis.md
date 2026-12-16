# Failure Analysis — Phase 03 (Workflow Orchestration)

| Scenario | Observed Outcome | Root Cause & Verification |
| :--- | :--- | :--- |
| Transient failure within budget (`2` failures) | `200`, `SUCCEEDED`, `retry_counts["process"] == 2` | Bounded retry loop recovered within `max_retries=2` |
| Transient failure exceeding budget (`3` failures) | `502`, `FAILED`, `RETRIES_EXHAUSTED` | Retry budget cap prevented infinite retries |
| Permanent error & empty payload | `422`, `FAILED`, `PERMANENT_TASK_ERROR` | Non-retryable handler bypassed retries (`0` retry attempts) |
| Malformed output from `ProcessTask` | `502`, `FAILED`, `MALFORMED_OUTPUT` | Output contract guard blocked corrupt progression to `VerifyOutput` |
| Step timeout (`delay > step_timeout_seconds`) | `504`, `TIMED_OUT`, `STEP_TIMEOUT` | Timeout boundary aborted hung execution cleanly |
| Unavailable `ExecutionStore` | `/ready -> 503`; `/executions -> 503 STATE_STORE_UNAVAILABLE` | Readiness probe and create guard prevented un-checkpointed runs |
| Active capacity saturation | `503 CAPACITY_EXCEEDED` | Bounded active execution counter protected process memory |
