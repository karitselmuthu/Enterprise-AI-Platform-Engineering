# 14 — Alternatives and Trade-Offs

> **Phase:** `01-api-gateway-ingress`

| Decision Area | Selected Option | Considered Alternatives | Trade-Off Analysis |
| :--- | :--- | :--- | :--- |
| **API Framework** | FastAPI | Flask, plain `http.server`, Starlette only | FastAPI gives Pydantic v2 validation, OpenAPI alignment, and async/sync route ergonomics without heavy boilerplate. |
| **Auth Mechanism** | Local HS256 JWT (`PyJWT`) | Static API keys, external OAuth server container | JWT exercises real claims (`exp`, `iss`, `aud`, `scopes`, `tenant_id`) like Cognito without running a heavy Keycloak container on 8 GB RAM. |
| **Rate Limiter** | In-memory window limiter | Redis container, Nginx `limit_req` | In-memory limiter keeps Phase 01 self-contained and fast (`< 1 ms`), reserving distributed Redis caching/state for Phases 04 & 06. |
| **Local AWS Emulation** | Scoped LocalStack (`apigateway,lambda,iam,logs`) | Full LocalStack, AWS-only testing | Scoping `SERVICES` keeps LocalStack under `1024 MB` RAM while letting Terraform validate AWS resource wiring locally. |
