# 09 — Acceptance Criteria

> **Phase:** `01-api-gateway-ingress`

| Criterion ID | Linked Requirements | Measurable Exit Condition |
| :--- | :--- | :--- |
| **AC-01** | `FR-001`, `FR-008`, `FR-009` | `/health`, `/ready`, `/api/v1/requests/validate`, `/api/v1/requests`, and `/metrics` return schema-valid responses with `X-Correlation-ID`. |
| **AC-02** | `FR-002`, `FR-003`, `NFR-003` | 100% of missing/expired/invalid JWT requests return `401`, 100% of forbidden scopes return `403`, and `backend.calls == 0` for all rejected requests. |
| **AC-03** | `FR-004`, `FR-005`, `FR-010` | Malformed JSON (`400`), oversized payload (`413`), unsupported content-type (`415`/`400`), and schema violations (`422`) return `ErrorEnvelope`. |
| **AC-04** | `FR-006`, `NFR-006`, `NFR-009` | Exceeding `rate_limit.requests_per_window` returns `429` with `Retry-After` and recovers automatically after `window_seconds`; limits change via YAML/env without code edits. |
| **AC-05** | `FR-007`, `FR-012`, `NFR-004`, `NFR-007` | Every request log is valid JSON with `correlation_id` and contains zero Bearer tokens, JWT secrets, or raw sensitive keys (`password`, `token`, `secret`, `api_key`). |
| **AC-06** | `FR-011`, `NFR-005` | All 12 failure-injection scenarios (`FI-001`–`FI-012`) return expected HTTP codes or safe startup/logging policy behavior. |
| **AC-07** | `NFR-001`, `NFR-002` | Measured local P95 latency `< 200 ms` and throughput `>= 50 req/s` in `tests/performance/test_load.py`. |
| **AC-08** | `NFR-008` | Local Docker memory capped (`<= 256 MB` app, `<= 1024 MB` LocalStack) and AWS cost analysis documented. |
