# ADR-002: Local JWT Authentication Aligned with Cognito Authorizer

- **Status:** Accepted
- **Date:** 2026-12-16
- **Phase:** `01-api-gateway-ingress`

## Context
Running an external identity provider container consumes scarce RAM on an 8 GB Mac, yet Phase 01 must validate real token expiration, issuer/audience checks, and role/scope claims.

## Decision
Implement local **JWT (HS256)** authentication via `PyJWT` with fail-closed behavior when the signing key/provider is unavailable, and configurable route/category RBAC in `config/gateway.yaml`.

## Consequences
- Positive: Zero extra container overhead; identical claim semantics to Cognito JWT authorizers.
- Negative: Local HS256 shared secret must be replaced by Cognito JWKS RS256 verification in AWS Sandbox/production.
