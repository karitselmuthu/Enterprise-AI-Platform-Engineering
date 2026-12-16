# 11 — Request Lifecycle

> **Phase:** `01-api-gateway-ingress`

![Gateway Request Processing and Failure Flow](diagrams/request-flow.svg)

*Interactive source: [request-flow.html](diagrams/request-flow.html)*

## Ordered Execution Stages

1. **Correlation (`correlation.py`):** Extract `X-Correlation-ID` if valid (alphanumeric/UUID, ≤64 chars) or mint a UUIDv4; bind to context and echo on all responses.
2. **Structured Logging (`logging.py`):** Emit entry/exit JSON logs containing `correlation_id`, route, status code, and latency, with sensitive keys redacted.
3. **Authentication (`authentication.py`):** On protected routes (`/api/v1/requests`, `/api/v1/requests/validate`, `/metrics`), validate `Authorization: Bearer <jwt>` signature, `iss`, `aud`, and `exp`.
4. **Authorization (`authorization.py`):** Verify route permission and request `category` role permissions from `config/gateway.yaml`.
5. **Rate Limiting (`rate_limiter.py`):** Check per-client/tenant quota before heavy parsing or backend dispatch; emit `429` + `Retry-After` when exceeded.
6. **Header & Payload Validation (`validation.py`):** Enforce `Content-Type: application/json`, payload size limit (`413`), valid JSON (`400`), and `GatewayServiceRequest` Pydantic rules (`422`).
7. **Routing & Mock Backend (`router.py`, `mock_backend.py`):** Forward validated request to primary `MockBackend` with configured timeout; optionally fail over to alternate healthy backend.
8. **Response / Error Normalization (`response_handler.py`, `error_handler.py`):** Return canonical `ServiceResponse` or `ErrorEnvelope` and update `metrics.py`.
