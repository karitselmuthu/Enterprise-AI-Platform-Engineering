# 10 — Architecture

> **Phase:** `01-api-gateway-ingress`

## Local Implementation Architecture

![Local API Gateway Architecture](diagrams/local-architecture.svg)

*Interactive source: [local-architecture.html](diagrams/local-architecture.html)*

## Proposed AWS Target Architecture

![Proposed AWS API Gateway Architecture](diagrams/aws-architecture.svg)

*Interactive source: [aws-architecture.html](diagrams/aws-architecture.html)*

## Trust Boundaries

1. **Untrusted Caller -> Gateway Ingress:** Unverified HTTP traffic enters here; no header or payload is trusted until authentication, authorization, rate limiting, and schema validation pass.
2. **Gateway Policy Core -> Mock Backend:** Only authenticated, authorized, rate-compliant, schema-validated `ServiceRequest` payloads cross into `MockBackend`.
3. **Gateway -> Logs & Metrics:** Only redacted JSON metadata crosses into logs/metrics; tokens, secrets, and raw credential fields are stripped.
