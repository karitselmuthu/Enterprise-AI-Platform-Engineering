# ADR-003: Configurable In-Memory Window Rate Limiter

- **Status:** Accepted
- **Date:** 2026-12-16
- **Phase:** `01-api-gateway-ingress`

## Context
Phase 01 must enforce rate limits (`HTTP 429` + `Retry-After`) and demonstrate automatic recovery when the throttling window resets, without introducing Phase 04/06 distributed stores prematurely.

## Decision
Implement a thread-safe, clock-injectable in-memory window rate limiter keyed by client/tenant ID and configured via `config/gateway.yaml`.

## Consequences
- Positive: Deterministic unit/recovery testing, `< 1 ms` overhead, zero Redis RAM overhead.
- Negative: Counts are per-process; horizontal multi-replica rate limiting will rely on AWS API Gateway throttling or shared cache in Phase 06.
