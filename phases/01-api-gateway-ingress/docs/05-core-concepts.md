# 05 — Core Concepts

> **Phase:** `01-api-gateway-ingress`

## 1. Why an Ingress Boundary Precedes AI & Compute Layers

An API Gateway acts as a **policy enforcement point (PEP)** at the perimeter. It handles cross-cutting ingress concerns once so downstream business, workflow, RAG, and model-routing layers remain clean and protected.

## 2. Request & Response Lifecycle

Every inbound request follows a deterministic pipeline:
1. **Correlation (`X-Correlation-ID`):** Assign or propagate a unique UUID so every log line, metric, and error response ties to one trace.
2. **Authentication (Who are you?):** Verify cryptographic JWT signature, `exp`/`nbf` timestamps, `iss`, and `aud`. Reject invalid/expired tokens with `401 Unauthorized` before parsing business payloads.
3. **Authorization (What can you do?):** Evaluate claims (`role`, `scopes`, `tenant_id`) against the target route and operation category. Reject insufficient permissions with `403 Forbidden`.
4. **Rate Limiting & Throttling (How fast can you call?):** Track per-client/tenant request counts within a time window. Reject bursts above the limit with `429 Too Many Requests` and `Retry-After`, protecting downstream capacity.
5. **Header & Payload Validation (Is the input well-formed?):** Reject unsupported `Content-Type`, oversized bodies (`413`), malformed JSON (`400`), or schema violations (`422`) before dispatching.
6. **Routing & Backend Invocation:** Forward the validated `ServiceRequest` to the downstream service with an explicit timeout budget.
7. **Standardized Response / Error Envelope:** Wrap results in `ServiceResponse` or `ErrorEnvelope` and redact sensitive tokens/payload fields in logs.

## 3. Authentication vs. Authorization

- **Authentication** establishes identity (`sub`, `tenant_id`, `iss`). Failure returns **401**.
- **Authorization** verifies permission for a specific action (`requests:submit`, `requests:read`, `metrics:read`). Failure returns **403**.
- **Fail-closed principle:** If the identity/key dependency is unavailable (`FI-003`), the gateway denies access safely rather than failing open.

## 4. Throttling & Window Reset Recovery

Rate limiting isolates noisy neighbors and runaway automation. Using a deterministic window counter (with injectable clock for testing), callers receive `429` once exhausted and automatically regain capacity as soon as the window resets—no manual restart required.

## 5. Failure Modes at the Gateway

- **Client errors (`4xx`):** Bad syntax (`400`), bad/expired auth (`401`), forbidden scope (`403`), payload too large (`413`), schema error (`422`), rate limit (`429`). Non-retryable except `429` after `Retry-After`.
- **Downstream/dependency errors (`5xx`):** Backend down (`503`), backend timeout (`504`). Marked `retryable: true` in `ErrorEnvelope` so callers can back off safely.
