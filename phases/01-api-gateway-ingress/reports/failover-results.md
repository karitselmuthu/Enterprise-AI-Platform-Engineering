# Failover Results — 01-api-gateway-ingress

- **Command:** `uv run pytest phases/01-api-gateway-ingress/tests/failover -v`
- **Outcome:** 1 passed (`test_alternate_backend_failover_succeeds_when_primary_down`).
- **Observed Result:** With `primary_backend.available=False`, `alternate_backend.available=True`, and `failover_enabled=True`:
  - `GET /ready` remained `200`
  - `POST /api/v1/requests` returned `202` with `data.backend == "alternate-backend"` and `data.failover_used == True`
  - `primary.calls == 0`, `alternate.calls == 1`
