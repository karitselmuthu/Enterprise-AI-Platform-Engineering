# 21 — Failure Injection Procedure

> **Phase:** `01-api-gateway-ingress`

Run all controlled failure-injection and boundary scenarios with:

```bash
./phases/01-api-gateway-ingress/scripts/inject-failure.sh
```

| ID | Injected Fault | Expected HTTP / Behavior |
| :--- | :--- | :--- |
| `FI-001` | Primary backend unavailable (`failover=false`) | `503` (`BACKEND_UNAVAILABLE`, `retryable: true`) |
| `FI-002` | Primary backend delay > timeout | `504` (`BACKEND_TIMEOUT`, `retryable: true`) |
| `FI-003` | Authentication provider unavailable | `503` (`AUTH_PROVIDER_UNAVAILABLE`, fail-closed, 0 backend calls) |
| `FI-004` | Rate limit exceeded | `429` (`RATE_LIMIT_EXCEEDED`, `Retry-After`) |
| `FI-005` | Expired JWT | `401` (`TOKEN_EXPIRED`) |
| `FI-006` | Insufficient role/scope | `403` (`FORBIDDEN`) |
| `FI-007` | Malformed JSON | `400` (`MALFORMED_JSON`) |
| `FI-008` | Oversized payload | `413` (`PAYLOAD_TOO_LARGE`) |
| `FI-009` | 100-request concurrent burst | Exactly 60 pass, 40 return `429` |
| `FI-010` | Application restart | Health & readiness restored |
| `FI-011` | Invalid configuration (`rate <= 0`, short secret) | Fail startup safely with `ConfigurationError` |
| `FI-012` | Logging sink failure | Fail-open policy keeps request succeeding (`202`) and tracks `logging_errors` |
