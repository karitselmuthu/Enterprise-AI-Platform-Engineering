# 15 — Code Design

> **Phase:** `01-api-gateway-ingress`

## Architectural Pattern

Phase 01 keeps HTTP transport (`FastAPI`, `lambda_handler.py`) thin and delegates every policy decision to single-purpose, dependency-injected modules under `src/config/`, `src/middleware/`, `src/handlers/`, and `src/application/`:

- **Config-driven behavior:** `Settings` loads `config/gateway.yaml` and `config/performance-targets.yaml` plus environment overrides and validates invariants eagerly (`FI-011`).
- **Explicit GatewayError hierarchy:** Handlers raise typed `GatewayError` subclasses (`AuthenticationError`, `AuthorizationError`, `RateLimitError`, `ValidationError`, `PayloadTooLargeError`, `BackendUnavailableError`, `BackendTimeoutError`), all normalized by `error_handler.py`.
- **Clock & Backend injection:** `RateLimiter` accepts a clock callable (`time.monotonic` by default) and `MockBackend` accepts fault/latency/failover state so tests run deterministically without `sleep()` loops.
