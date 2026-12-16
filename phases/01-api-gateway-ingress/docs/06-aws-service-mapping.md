# 06 — AWS Service Mapping

> **Phase:** `01-api-gateway-ingress`

## Local Implementation vs. AWS Managed Equivalents

| Capability | Local Python Implementation | LocalStack / Docker | AWS Sandbox / Production Equivalent |
| :--- | :--- | :--- | :--- |
| **Ingress HTTP Endpoint** | FastAPI + Uvicorn (`src/application/main.py`) | API Gateway v1/v2 (`apigateway`) | Amazon API Gateway (HTTP API or REST API) |
| **Authentication (JWT)** | Local HS256 JWT validator (`src/handlers/authentication.py`) | IAM / Lambda authorizer stub | Amazon Cognito User Pools + JWT Authorizer |
| **Authorization** | Role & scope matrix (`src/handlers/authorization.py`) | IAM policies / custom authorizer | API Gateway Lambda Authorizer + IAM Roles |
| **Rate Limiting & Quotas** | Configurable in-memory window limiter (`src/handlers/rate_limiter.py`) | API Gateway stage throttling | API Gateway Usage Plans, Throttling, AWS WAF Rate Rules |
| **Request Validation** | Pydantic models + JSON Schema (`src/handlers/validation.py`) | API Gateway request validator | API Gateway Request Validators + Models |
| **Backend Compute Adapter** | `MockBackend` + `lambda_handler.py` | LocalStack `lambda` | AWS Lambda (Python 3.11+ runtime) |
| **Structured Logging** | JSON formatter with redaction (`src/middleware/logging.py`) | LocalStack `logs` | Amazon CloudWatch Logs |
| **Metrics** | In-memory counters & latency quantiles (`src/middleware/metrics.py`) | Local metrics endpoint | Amazon CloudWatch Metrics / EMF |
| **Infrastructure as Code** | `infrastructure/terraform/*.tf` | Terraform + LocalStack provider | Terraform AWS Provider |

## Behavioral Parity Notes

1. **API Gateway Throttling vs. In-Memory Limiter:** AWS API Gateway enforces token-bucket burst/steady-state throttling at the edge before Lambda invocation; locally, our `RateLimiter` executes before route dispatch to mirror that protective boundary.
2. **Lambda Proxy Integration:** `src/handlers/lambda_handler.py` accepts AWS API Gateway Proxy Event payloads (`httpMethod`/`requestContext.http.method`, `path`, `headers`, `body`) so the same validation, auth, and routing pipeline runs inside AWS Lambda or LocalStack without rewriting business logic.
