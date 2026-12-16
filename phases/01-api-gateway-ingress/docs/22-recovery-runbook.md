# 22 — Recovery Runbook

> **Phase:** `01-api-gateway-ingress`

## Automated Verification

```bash
./phases/01-api-gateway-ingress/scripts/recovery-check.sh
```

## Operational Restoration Procedures

1. **Primary Backend Outage (`503`):**
   - Check `/ready` and backend health logs by `correlation_id`.
   - If `GATEWAY_FAILOVER_ENABLED=true` and an alternate backend is healthy, traffic shifts automatically.
   - Restore primary backend health and verify `/ready` returns `200` and `/api/v1/requests` returns `202`.
2. **Throttling Spike (`429`):**
   - Clients honor `Retry-After` header; capacity restores automatically on window expiration.
   - If legitimate burst capacity increased, raise `rate_limit.requests_per_window` in `config/gateway.yaml` (or `GATEWAY_RATE_LIMIT_REQUESTS`) without code changes.
3. **Authentication Provider Outage (`AUTH_PROVIDER_UNAVAILABLE`):**
   - Gateway fails closed (`503`) to protect downstream services; restore provider availability and re-verify `/ready`.
4. **Bad Configuration (`ConfigurationError` on boot):**
   - Revert invalid `GATEWAY_*` env vars or YAML values and restart the application/container.
