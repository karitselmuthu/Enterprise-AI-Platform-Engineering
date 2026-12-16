# 12 — Failure Points

> **Phase:** `01-api-gateway-ingress`

| Failure Point | Condition | HTTP Status | Error Code | Downstream Touched? |
| :--- | :--- | :---: | :--- | :---: |
| Correlation / Headers | Missing/invalid `Content-Type` on `POST` | `400` / `415` | `INVALID_CONTENT_TYPE` | No |
| Payload Size | Body exceeds `max_payload_bytes` | `413` | `PAYLOAD_TOO_LARGE` | No |
| JSON Parser | Malformed JSON body | `400` | `MALFORMED_JSON` | No |
| Schema Validator | Missing required fields or invalid category | `422` | `VALIDATION_ERROR` | No |
| Authentication | Missing, malformed, tampered, or expired JWT | `401` | `UNAUTHORIZED` | No |
| Auth Key Provider | Signing key / provider unavailable (`FI-003`) | `401` / `503` | `AUTH_PROVIDER_UNAVAILABLE` | No |
| Authorization | Insufficient role or scope (`FI-006`) | `403` | `FORBIDDEN` | No |
| Rate Limiter | Exceeded `requests_per_window` (`FI-004`, `FI-009`) | `429` | `RATE_LIMIT_EXCEEDED` | No |
| Mock Backend | Backend unavailable (`FI-001`) | `503` | `BACKEND_UNAVAILABLE` | Yes (aborted) |
| Mock Backend | Backend exceeds timeout (`FI-002`) | `504` | `BACKEND_TIMEOUT` | Yes (timed out) |
| Config Loader | Invalid configuration on startup (`FI-011`) | Startup abort | `ConfigurationError` | N/A |
| Logging Sink | Logger emission failure (`FI-012`) | Request continues | Degraded log policy | Depends on route |
