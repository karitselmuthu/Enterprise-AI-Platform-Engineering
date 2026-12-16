# Failure Scenarios — Phase 03 (Workflow Orchestration)

| Failure ID | Injected Fault | Route / Trigger | Expected & Verified State |
| :--- | :--- | :--- | :--- |
| FI-301 | Transient failure within budget | `simulate_transient_failures: 2` | Retried twice in `ProcessTask`, completed `SUCCEEDED` |
| FI-302 | Retry budget exhausted | `simulate_transient_failures: 3` | HTTP `502`, status `FAILED`, `RETRIES_EXHAUSTED` |
| FI-303 | Permanent business failure | `simulate_permanent_error: true` | HTTP `422`, status `FAILED`, `0` retries |
| FI-304 | Malformed task output | `simulate_malformed_output: true` | HTTP `502`, status `FAILED`, `MALFORMED_OUTPUT` |
| FI-305 | Step timeout exceeded | `simulate_step_delay_seconds > step_timeout_seconds` | HTTP `504`, status `TIMED_OUT`, `STEP_TIMEOUT` |
| FI-306 | Execution store unavailable | `store.set_available(False)` | `/ready` -> `503`; `POST /executions` -> `503 STATE_STORE_UNAVAILABLE` |
| FI-307 | Invalid startup configuration | Bad `configs.json` env overrides | Fail-fast `WorkflowConfigError` at startup |
