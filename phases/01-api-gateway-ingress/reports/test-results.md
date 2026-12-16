# Test Results — 01-api-gateway-ingress

> **Question answered:** What evidence proves the implementation works?

## Summary

- **Command:** `./phases/01-api-gateway-ingress/scripts/validate.sh`
- **Static Lint (`ruff check`):** Passed (`All checks passed!`)
- **Automated Suite (`pytest`):** **49 passed** in `2.92s` (0 failed, 0 skipped)
- **Statement Coverage (`phases/01-api-gateway-ingress/src`):** **96%** (`633` statements, `27` missed)
- **Machine-Readable Artifacts:** `reports/junit.xml`, `reports/coverage.xml`

| Suite | Command | Outcome | Notes |
| :--- | :--- | :--- | :--- |
| Unit | `uv run pytest phases/01-api-gateway-ingress/tests/unit -v` | Passed | Auth, authz, validation, rate limiter, error/redaction, settings |
| Integration | `uv run pytest phases/01-api-gateway-ingress/tests/integration -v` | Passed | All 5 endpoints, 100 valid fixtures, Lambda v1/v2 proxy |
| Negative | `uv run pytest phases/01-api-gateway-ingress/tests/negative -v` | Passed | 50 invalid fixtures + empty/non-JSON payloads |
| Edge Cases | `uv run pytest phases/01-api-gateway-ingress/tests/edge_case -v` | Passed | 50 boundary rows, exact `65,536 B` boundary, 100 concurrent burst, 50 duplicates |
| Failure Injection | `./phases/01-api-gateway-ingress/scripts/inject-failure.sh` | Passed (10/10 in `0.48s`) | `FI-001`–`FI-012` verified |
| Failover & Recovery | `./phases/01-api-gateway-ingress/scripts/recovery-check.sh` | Passed (4/4 in `0.05s`) | Backend/auth recovery, rate-limit window reset, restart, alternate backend failover |
| Performance | `uv run python ...` / `tests/performance/test_load.py` | Passed | 1,000 requests in `0.934s` (`1071.0 req/s`, P95 `1.232 ms`) |
| Security | `uv run pytest phases/01-api-gateway-ingress/tests/security -v` | Passed | 30 auth + 30 authz scenarios, protected `/metrics`, redacted logs |
