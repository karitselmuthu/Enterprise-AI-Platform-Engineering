# 23 — Failover Strategy

> **Phase:** `01-api-gateway-ingress`

## Failover Modes

1. **Backend Failover (`BackendRouter`):** When `primary_backend.available` is `False` and `failover_enabled=True`, `BackendRouter` checks `alternate_backend.available` and routes valid requests to the healthy alternate backend (`failover_used: true`), keeping `/ready` at `200`.
2. **Fail-Closed Security Dependencies:** Authentication outages NEVER fail open (`FI-003`); requests are rejected before reaching any backend.
3. **Fail-Open Telemetry Policy:** Logging sink write errors increment `logging_errors` without dropping valid customer traffic (`FI-012`).
