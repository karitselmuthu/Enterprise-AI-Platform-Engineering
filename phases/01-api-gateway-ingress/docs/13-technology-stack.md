# 13 — Technology Stack

> **Phase:** `01-api-gateway-ingress`

| Capability | Local Implementation | AWS Alignment | Rationale |
| :--- | :--- | :--- | :--- |
| Programming language | Python 3.11+ | Python Lambda runtime | Matches root monorepo (`shared/`, `reference-app/`) and AWS Lambda Python runtime |
| API framework | FastAPI + Uvicorn | Amazon API Gateway + Lambda | Fast ASGI server, automatic OpenAPI generation, clean middleware & dependency hooks |
| Request validation | Pydantic v2 + JSON Schema | API Gateway request validators | Single source of truth for typed contracts across `shared/` and Phase 01 |
| Authentication | Local JWT (`PyJWT`, HS256) | Amazon Cognito JWT authorizer | Standard Bearer JWT claims (`sub`, `iss`, `aud`, `exp`, `role`, `scopes`, `tenant_id`) |
| Authorization | Role & scope validation | Authorizer + IAM policies | Declarative config-driven RBAC/scope matrix in `config/gateway.yaml` |
| Rate limiting | Thread-safe in-memory window limiter | API Gateway throttling / WAF | Zero external database dependency, sub-millisecond overhead on 8 GB Mac |
| Backend | `MockBackend` (primary + alternate) | AWS Lambda | Isolates Phase 01 from Phase 02+ compute and model routing |
| Logging | Structured JSON logger + redaction | Amazon CloudWatch Logs | 100% correlation ID tracing with zero secret leakage |
| Testing | Pytest + HTTPX | AWS sandbox validation | Fast in-process ASGI tests plus load/failure/recovery automation |
| Infrastructure | Terraform + LocalStack + Docker/Colima | Terraform AWS Provider | Reproducible infra with capped memory for 8 GB Mac |
