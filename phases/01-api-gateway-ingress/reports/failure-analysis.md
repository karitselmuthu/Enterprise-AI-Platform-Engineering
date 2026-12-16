# Failure Analysis — 01-api-gateway-ingress

All 12 failure-injection scenarios (`FI-001` through `FI-012`) were executed via `./phases/01-api-gateway-ingress/scripts/inject-failure.sh` (`10 passed in 0.48s`) and `tests/edge_case/` / `tests/recovery/`.

## Scenario Log

| ID | Injected Fault | Expected Behavior | Observed Behavior | Status |
| :--- | :--- | :--- | :--- | :--- |
| `FI-001` | Backend unavailable | Controlled `503` (`BACKEND_UNAVAILABLE`, `retryable: true`) | `503` returned with `ErrorEnvelope` | Passed |
| `FI-002` | Backend timeout (`0.2s > 0.02s`) | Controlled `504` (`BACKEND_TIMEOUT`, `retryable: true`) | `504` returned; `backend.calls == 0` | Passed |
| `FI-003` | Auth provider unavailable | Deny access safely (`503`, 0 backend calls) | `503 AUTH_PROVIDER_UNAVAILABLE`, `backend.calls == 0` | Passed |
| `FI-004` | Rate limit exceeded | `429` (`RATE_LIMIT_EXCEEDED`, `Retry-After`) | `429` returned with `Retry-After` | Passed |
| `FI-005` | Expired JWT | `401` (`TOKEN_EXPIRED`) | `401` returned | Passed |
| `FI-006` | Insufficient role/scope | `403` (`FORBIDDEN`) | `403` returned | Passed |
| `FI-007` | Malformed JSON | `400` (`MALFORMED_JSON`) | `400` returned | Passed |
| `FI-008` | Oversized payload (`> max_payload_bytes`) | `413` (`PAYLOAD_TOO_LARGE`) | `413` returned | Passed |
| `FI-009` | 100-request concurrent burst (limit 60) | 60 pass (`202`), 40 throttled (`429`) | Exactly 60 `202` and 40 `429` | Passed |
| `FI-010` | Application restart | Health and readiness restored | `/health=200`, `/ready=200`, `/requests=202` | Passed |
| `FI-011` | Invalid configuration | Fail startup safely | `ConfigurationError` raised | Passed |
| `FI-012` | Logging sink failure | Fail-open policy keeps traffic flowing | `202` returned; `logging_errors >= 1` | Passed |
