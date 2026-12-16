# Security Assessment — 01-api-gateway-ingress

- **Suite:** `tests/security/test_access_control.py` + `tests/unit/test_authentication.py` + `tests/unit/test_authorization.py`
- **Validated Controls:**
  - **Authentication (`NFR-003`):** All 30 synthetic auth scenarios (valid, missing header, Basic scheme, expired, bad signature, wrong issuer) returned expected `202` or `401` with `0` unauthorized backend calls.
  - **Authorization:** All 30 synthetic RBAC/scope scenarios + `/metrics` protection returned expected `202` or `403`, including cross-tenant isolation enforcement.
  - **Log Privacy (`NFR-007`):** Captured JSON log lines verified `0` occurrences of raw Bearer tokens or sensitive keys (`api_key`), while carrying `correlation_id` on 100% of records (`NFR-004`).
  - **Fail-Closed Auth (`FI-003`):** Simulated auth provider outage returned `503` with `0` backend invocations.
