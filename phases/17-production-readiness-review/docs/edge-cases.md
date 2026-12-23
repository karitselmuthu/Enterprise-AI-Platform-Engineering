# Edge Cases — Enterprise Architecture and Production-Readiness Review

> **Question answered:** What unexpected situations can occur?

| Edge Case | Expected Behaviour | Verification |
| :--- | :--- | :--- |
| Evaluating `production` while `PRR-01` is deferred | Verdict is `BLOCKED` and `/prr/signoff` rejects with `409 SIGNOFF_BLOCKED` | `tests/negative/` |
| Waiving production-blocking `PRR-01` without `allow_critical_override` | Rejected with `409 RISK_WAIVER_BLOCKED` | `tests/edge_cases/` |
| Requested budget `> $15` USD or `confirm_sandbox_cleanup = false` | FinOps pillar fails and verdict transitions to `BLOCKED` | `tests/negative/`, `tests/recovery/` |
| Telemetry/CloudWatch or Budgets outage during evaluation | Fails closed (`503 GOVERNANCE_DEPENDENCY_UNAVAILABLE`) without issuing false approval | `tests/failure_injection/`, `tests/failover/` |
| Unauthorized signoff caller role or fault toggle without `ALLOW_FAULT_INJECTION=true` | Fails closed (`403 SIGN_OFF_DENIED` / `403 FAULT_INJECTION_DISABLED`) | `tests/security/` |
