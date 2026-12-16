# Acceptance Criteria — Phase 03 (Workflow Orchestration)

Phase 03 meets completion requirements when automated validation and local execution prove:
1. A normal five-step request reaches `SUCCEEDED` with 5 completed checkpointed steps recorded in order.
2. Transient failures recover automatically within `max_retries` and transition to `FAILED` once retries exhaust.
3. Permanent errors and malformed task outputs terminate in `FAILED` with `retry_count == 0` for the failing step.
4. Timeouts route deterministically to `TIMED_OUT` within `step_timeout_seconds`.
5. Pausing after any intermediate step and interrupting mid-workflow resume cleanly at the exact next step (`index + 1`) and reach `SUCCEEDED` without repeating already completed steps or skipping intermediate steps.
6. All unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security tests pass alongside DevSecOps scans (`ruff`, `gitleaks`, `trivy`, `checkov`).
