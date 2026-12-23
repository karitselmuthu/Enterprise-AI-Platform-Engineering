# Failure Analysis — 17-production-readiness-review

Record fault-injection experiments, observed failure behavior, blast radius, and corrective actions.

## Scenario Log

| ID | Injected Fault / Gate Condition | Expected Behavior | Observed Behavior | Status |
| :--- | :--- | :--- | :--- | :---: |
| FI-01 | `cloudwatch` telemetry outage (`allow_fault_injection=true`) | Fail closed (`503 GOVERNANCE_DEPENDENCY_UNAVAILABLE`), zero un-audited approvals | Returned HTTP `503` without persisting report | **PASSED** |
| FI-02 | `iam_denied` governance denial | Fail closed (`403 IAM_ACCESS_DENIED`), scrubbed logs | Returned HTTP `403`, token redacted `[REDACTED]` | **PASSED** |
| FI-03 | `budgets` API outage | Fail closed (`503`) then recover to `CONDITIONAL_APPROVAL` once cleared | Verified `503 -> 200 CONDITIONAL_APPROVAL` failover recovery | **PASSED** |
| FI-04 | `unclean_sandbox` / `confirm_sandbox_cleanup=false` | Verdict `BLOCKED`, sign-off rejected (`409 SIGNOFF_BLOCKED`), recovers after cleanup | Verified `BLOCKED` (`409` on signoff) -> `CONDITIONAL_APPROVAL` after cleanup | **PASSED** |
| FI-05 | `target_environment=production` with deferred `PRR-01` | Hard `BLOCKED` verdict preventing false production approval | Returned `BLOCKED` (`PRR-01 deferred`) & blocked `PRR-01` waiver (`409`) | **PASSED** |
| FI-06 | Fault toggle attempted with `ALLOW_FAULT_INJECTION=false` or `PLATFORM_ENV=prod` | Rejected with `403 FAULT_INJECTION_DISABLED` | Verified `403` in strict default and production-mode tests | **PASSED (Expected Rejection)** |
