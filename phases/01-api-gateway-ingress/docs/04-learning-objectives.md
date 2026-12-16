# 04 — Learning Objectives

> **Phase:** `01-api-gateway-ingress`  
> **Guiding Principle:** Manage authentication, request validation, throttling and API access independently of model routing.

## Objective-to-Capability Mapping

| ID | Learning Objective | Practical Application Capability | Verification Artifact |
| :--- | :--- | :--- | :--- |
| **LO-01** | Understand API gateway fundamentals and separation of concerns | Decoupled FastAPI ingress router forwarding to an abstract `MockBackend` interface without model-routing logic | `src/application/router.py`, `src/application/mock_backend.py` |
| **LO-02** | Understand end-to-end HTTP request and response lifecycles | Ordered pipeline: correlation ID → authn → authz → rate limit → validation → backend dispatch → standardized response/error | `src/application/main.py`, `docs/11-request-lifecycle.md` |
| **LO-03** | Implement authentication and authorization at the ingress edge | HS256 JWT signature/expiry/issuer validation + role/scope permission matrix per endpoint and category | `src/handlers/authentication.py`, `src/handlers/authorization.py` |
| **LO-04** | Understand throttling, rate limiting, and quota recovery | Configurable fixed/sliding window rate limiter returning HTTP `429` + `Retry-After` and auto-recovering on window reset | `src/handlers/rate_limiter.py`, `tests/recovery/test_rate_limit_recovery.py` |
| **LO-05** | Understand API failure, timeout, and recovery behavior | Controlled `503`/`504` error envelopes, dependency outage safe-fail (`401`/`503`), and automatic/failover recovery | `src/handlers/error_handler.py`, `tests/failure_injection/`, `tests/failover/` |
| **LO-06** | Understand AWS API Gateway & Cognito alignment | Mapping local modules to API Gateway, Cognito JWT Authorizer, Lambda proxy handler, and CloudWatch Logs via Terraform & LocalStack | `src/handlers/lambda_handler.py`, `infrastructure/terraform/`, `docs/06-aws-service-mapping.md` |
