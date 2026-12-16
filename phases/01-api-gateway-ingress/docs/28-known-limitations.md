# 28 — Known Limitations

> **Phase:** `01-api-gateway-ingress`

1. **Single-process in-memory rate limiter:** `InMemoryRateLimiter` counts are local to one Python worker process; multi-instance horizontal throttling is deferred to AWS API Gateway usage plans / Phase 06 shared caching.
2. **HS256 shared secret locally:** Local JWT verification uses symmetric `HS256` instead of remote JWKS `RS256` rotation (AWS Cognito handles `RS256` JWKS in sandbox/production).
3. **Mock downstream backend:** `MockBackend` wraps `reference-app` synchronously rather than real Phase 02+ Lambda/ECS/Step Functions invocations.
4. **Live container / AWS Sandbox stages not yet executed:** Docker/Colima, LocalStack `terraform apply`, and live AWS Sandbox runs are configured and syntax-checked (`terraform fmt -check`), pending interactive Colima/AWS execution.
