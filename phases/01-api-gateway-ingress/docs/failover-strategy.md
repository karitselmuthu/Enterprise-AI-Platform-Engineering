# Failover Strategy — API Gateway and Ingress

> **Question answered:** What happens when a dependency fails?

See [23 — Failover Strategy](23-failover-strategy.md) and [21 — Failure Injection Procedure](21-failure-injection.md):
- Primary backend outage fails over automatically to `alternate_backend` when `failover_enabled=True` (`tests/failover/test_backend_failover.py`), or returns controlled `503` (`BACKEND_UNAVAILABLE`).
- Auth provider outage fails closed (`503 AUTH_PROVIDER_UNAVAILABLE`, 0 backend calls).
- Logging sink failure fails open (`FI-012`) while tracking `logging_errors`.
