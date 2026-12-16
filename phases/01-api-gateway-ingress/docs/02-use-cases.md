# 02 — Enterprise Use Cases and User Journeys

> **Phase:** `01-api-gateway-ingress`  
> **Reference Contracts:** [contracts.py](../../../shared/src/platform_shared/contracts.py) · [service_requests.jsonl](../../../datasets/service_requests.jsonl)

## 1. Primary Business Use Cases

The Enterprise Service Request Application handles four core request categories at the API Gateway ingress boundary:

| ID | Category | Primary Consumer | Business Intent | Expected Gateway Outcome |
| :--- | :--- | :--- | :--- | :--- |
| **UC-01** | `knowledge-query` | Finance / Engineering analysts (`acme-fin`) | Query enterprise policy or platform knowledge | Authenticate caller, verify `requests:read`/`requests:submit` scope, validate query payload, route to backend (`202`/`200` with correlation ID) |
| **UC-02** | `incident-triage` | SRE / On-call engineers (`acme-eng`) | Submit incident context for automated triage | Enforce burst throttling, validate severity and service fields, forward to backend, track latency & outcome |
| **UC-03** | `access-request` | Security Operations / Developers (`acme-sec`) | Request time-bound sandbox or resource access | Strict JWT + role verification, reject unprivileged scopes (`403`), validate duration bounds, audit request ID |
| **UC-04** | `deployment-approval` | CI/CD release bots (`acme-plat`) | Request phase/version deployment approval | Machine-client token verification, enforce rate limit against runaway CI loops, return standardized response |

## 2. Operational & Administrative Use Cases

| ID | Endpoint / Action | Actor | Expected Gateway Outcome |
| :--- | :--- | :--- | :--- |
| **UC-05** | `GET /health` | Container runtime / Load balancer | Fast liveness response (`200 OK`) without invoking downstream backend |
| **UC-06** | `GET /ready` | Orchestrator / Smoke test | Readiness status verifying gateway configuration and downstream health policy |
| **UC-07** | `POST /api/v1/requests/validate` | Client SDK / Pre-flight check | Validate headers, auth, and payload schema without dispatching to downstream execution |
| **UC-08** | `GET /metrics` | Platform Ops / Monitoring (protected) | Return operational counters and latency snapshots only to authorized monitoring/admin roles |

## 3. Core User & System Journeys

### Journey A — Happy Path: Authorized Service Request Submission
1. Consumer sends `POST /api/v1/requests` with `Authorization: Bearer <jwt>`, `Content-Type: application/json`, and optional `X-Correlation-ID`.
2. Gateway assigns or preserves the correlation ID and logs request arrival (without credentials or raw sensitive payload fields).
3. Gateway verifies JWT signature, issuer, audience, and expiry (`Authentication`).
4. Gateway checks caller role/scope against the requested operation (`Authorization`).
5. Gateway checks sliding/fixed window quota for the client/tenant (`Rate Limiter`).
6. Gateway validates required headers and body schema (`Request Validation`).
7. Gateway routes the validated request to the mock backend and wraps the result in a standardized `ServiceResponse` with `X-Correlation-ID`.

### Journey B — Unhappy Paths: Early Rejection at the Edge
- **Missing / Expired / Tampered Token:** Gateway halts before authorization or routing and returns HTTP `401` with a standardized `ErrorEnvelope`.
- **Insufficient Role / Scope:** Authenticated caller requesting a privileged category or `/metrics` without permission receives HTTP `403`.
- **Rate Limit Exceeded:** Caller exceeding configured RPS/window quota receives HTTP `429` with `Retry-After` guidance; service recovers automatically when the window resets.
- **Malformed JSON / Missing Fields / Oversized Body:** Gateway rejects with HTTP `400` / `422` / `413` before touching the backend.

### Journey C — Downstream Failure & Timeout Handling
1. Valid, authorized request passes all ingress checks and is dispatched to the mock backend.
2. Mock backend is unavailable or exceeds the configured timeout budget.
3. Gateway catches the failure, emits structured error logs and metrics, and returns a controlled HTTP `503` (unavailable) or `504` (timeout) using the standard error contract.
