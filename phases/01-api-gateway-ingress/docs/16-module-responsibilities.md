# 16 — Module Responsibilities

> **Phase:** `01-api-gateway-ingress`

| Order | File | Primary Classes / Functions | Responsibility |
| :---: | :--- | :--- | :--- |
| `01` | `src/config/settings.py` | `GatewaySettings`, `load_settings()` | Load & validate YAML + env config (`FI-011` fail-fast) |
| `02` | `src/application/models.py` | `GatewayRequest`, `GatewayResponse`, `GatewayErrorEnvelope`, `HealthStatus`, `MetricsSnapshot` | Typed Pydantic contracts matching `contracts/*.schema.json` |
| `03` | `src/middleware/correlation.py` | `resolve_correlation_id()`, `CorrelationMiddleware` | Mint/validate `X-Correlation-ID` and bind ContextVar |
| `04` | `src/middleware/logging.py` | `GatewayLogger`, `redact_mapping()` | Redacted JSON structured logging resilient to sink errors (`FI-012`) |
| `05` | `src/handlers/authentication.py` | `JWTAuthenticator`, `AuthContext` | HS256 JWT decode/verify + provider-unavailable handling (`FI-003`, `FI-005`) |
| `06` | `src/handlers/authorization.py` | `Authorizer` | Route scope and request category role enforcement (`FI-006`) |
| `07` | `src/handlers/rate_limiter.py` | `InMemoryRateLimiter`, `RateLimitDecision` | Per-client/tenant sliding/fixed window throttling & auto-reset |
| `08` | `src/handlers/validation.py` | `RequestValidator` | Header (`Content-Type`), size (`413`), JSON (`400`), schema (`422`) validation |
| `09` | `src/handlers/error_handler.py` | `GatewayError`, `error_to_http_response()` | Centralized mapping from exceptions to `ErrorEnvelope` |
| `10` | `src/handlers/response_handler.py` | `build_success_response()` | Canonical `GatewayResponse` + `X-Correlation-ID` response builder |
| `11` | `src/application/mock_backend.py` | `MockBackend`, `FailoverBackendRouter` | Simulated downstream service with fault/timeout & alternate failover |
| `12` | `src/application/router.py` | `create_router()` | Endpoint routes (`/health`, `/ready`, `/api/v1/requests/validate`, `/api/v1/requests`, `/metrics`) |
| `13` | `src/middleware/metrics.py` | `MetricsRegistry` | Thread-safe request count, status code, and latency percentiles |
| `14` | `src/application/main.py` | `create_app()`, `app` | FastAPI initialization, middleware, exception handlers, state wiring |
| `15` | `src/handlers/lambda_handler.py` | `lambda_handler()` | AWS API Gateway v1/v2 proxy event adapter invoking the FastAPI ASGI app |
