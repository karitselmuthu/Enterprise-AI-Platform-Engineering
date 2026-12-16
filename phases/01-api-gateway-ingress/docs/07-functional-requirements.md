# 07 — Functional Requirements

> **Phase:** `01-api-gateway-ingress`

| Requirement ID | Functional Requirement | Detailed Behavior & Acceptance Condition | Implementing Module |
| :--- | :--- | :--- | :--- |
| **FR-001** | Accept incoming API requests | Expose `GET /health`, `GET /ready`, `POST /api/v1/requests/validate`, `POST /api/v1/requests`, and `GET /metrics` over HTTP JSON. | `src/application/router.py` |
| **FR-002** | Authenticate the requesting client | Verify `Authorization: Bearer <token>` JWT signature, issuer, audience, and expiration on protected routes; return HTTP `401` on missing, malformed, tampered, or expired tokens, and `503` (or `401` fail-closed) if auth key store is unavailable. | `src/handlers/authentication.py` |
| **FR-003** | Authorize access to the requested operation | Enforce role/scope permissions per endpoint and per request `category` (`knowledge-query`, `incident-triage`, `access-request`, `deployment-approval`, and `metrics:read`); return HTTP `403` when insufficient. | `src/handlers/authorization.py` |
| **FR-004** | Validate request headers | Require `Content-Type: application/json` on `POST` endpoints, enforce configurable `max_payload_bytes` (`413` if exceeded), and sanitize/validate `X-Correlation-ID`. | `src/handlers/validation.py`, `src/middleware/correlation.py` |
| **FR-005** | Validate request payload | Parse JSON safely (`400` on malformed JSON) and validate against `RequestSchema` (`422` on missing/invalid fields or unsupported category); support dry-run validation via `/api/v1/requests/validate`. | `src/handlers/validation.py`, `src/application/models.py` |
| **FR-006** | Enforce rate limits | Apply configurable per-client/tenant rate limits per time window; return HTTP `429` with `Retry-After` header when exceeded and automatically recover once the window resets. | `src/handlers/rate_limiter.py` |
| **FR-007** | Generate correlation IDs | Preserve a valid inbound `X-Correlation-ID` or mint a UUIDv4 correlation ID on every request; echo `X-Correlation-ID` in response headers, response body, and all log records. | `src/middleware/correlation.py` |
| **FR-008** | Route valid requests to a mock backend | Dispatch validated, authorized requests to the configured primary `MockBackend` (or alternate healthy backend on configured failover) with bounded timeout. | `src/application/router.py`, `src/application/mock_backend.py` |
| **FR-009** | Return standardized responses | Wrap all successful operations in the canonical `ServiceResponse` JSON contract (`request_id`, `correlation_id`, `status`, `layer`, `data`, `completed_at`). | `src/handlers/response_handler.py` |
| **FR-010** | Handle invalid and unauthorized requests | Map all client/validation/auth/rate errors through centralized `ErrorHandler` into `ErrorEnvelope` (`request_id`, `correlation_id`, `error_code`, `message`, `retryable`, `layer`) with no stack traces. | `src/handlers/error_handler.py` |
| **FR-011** | Handle backend failures and timeouts | Catch backend unavailability (`503`) and timeout (`504`) exceptions deterministically, mark `retryable: true`, and optionally fail over to alternate healthy backend when enabled. | `src/application/mock_backend.py`, `src/handlers/error_handler.py` |
| **FR-012** | Record request outcomes | Emit structured JSON logs (with zero credentials or sensitive payload leaks) and increment operational metrics counters by endpoint, status code, and latency. | `src/middleware/logging.py`, `src/middleware/metrics.py` |
