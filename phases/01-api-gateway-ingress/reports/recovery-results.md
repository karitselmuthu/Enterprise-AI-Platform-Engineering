# Recovery Results — 01-api-gateway-ingress

- **Command:** `uv run pytest phases/01-api-gateway-ingress/tests/recovery -v`
- **Outcome:** 3 passed (`test_backend_and_auth_recovery_restores_traffic`, `test_rate_limit_recovers_after_window_resets`, `test_application_restart_restores_health_and_readiness`).
- **Verified Behaviors:**
  - Restoring `primary_backend.available = True` transitions `/ready` from `503` back to `200` and `/api/v1/requests` to `202`.
  - Restoring `authenticator.provider_available = True` immediately resumes authenticated traffic.
  - Advancing clock past `window_seconds` resets `InMemoryRateLimiter` without manual intervention (`NFR-006`).
  - Restarting `create_app()` after correcting invalid configuration restores full readiness (`FI-010`).
