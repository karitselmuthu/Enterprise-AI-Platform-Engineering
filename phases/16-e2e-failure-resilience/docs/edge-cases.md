# Edge Cases — End-to-End Failure and Resilience Validation

> **Question answered:** What unexpected situations can occur?

| Edge Case | Expected Behaviour | Verification |
| :--- | :--- | :--- |
| Identical `idempotency_key` + identical payload | Returns prior record with `idempotent_replay=True`, `side_effect_count=1`, zero new executions | `tests/edge_cases/`, AWS Sandbox |
| Identical `idempotency_key` + modified payload | Rejected with HTTP `409 IDEMPOTENCY_CONFLICT` | `tests/negative/` |
| Fault injection sent when `ALLOW_FAULT_INJECTION=false` or `PLATFORM_ENV=prod` | Rejected fail-closed with HTTP `403 FAULT_INJECTION_DISABLED` | `tests/negative/`, `tests/security/` |
| Transient failure count `<= max_retries` vs `> max_retries` | Recovers at count `2`; transitions to `FAILED` (`RETRIES_EXHAUSTED`) at `3` | `tests/failover/` |
| Resume attempted on `COMPLETED` or `ACCESS_DENIED` run | Rejected with `409 NON_RECOVERABLE_STATE` | `tests/edge_cases/` |
| Unauthorized caller / IAM denial | Zero retries; fails closed with `ACCESS_DENIED` and zero S3 objects | `tests/security/`, AWS Sandbox |
