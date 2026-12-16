# Execution Results — 01-api-gateway-ingress

| Stage | Environment | Status | Evidence |
| :--- | :--- | :--- | :--- |
| `10.1` | Local Python | **Passed** | `scripts/smoke-test.sh` returned `/health=200`, `/ready=200`, `/validate=200`, `/requests=202` |
| `10.2` | FastAPI OpenAPI / ASGI | **Passed** | `tests/integration/test_api.py` & `test_gateway_backend.py` passed via `TestClient` |
| `10.3` | Docker and Colima | Configured (Pending live run) | `Dockerfile` and `docker-compose.yaml` (`256m` mem limit) authored; not started in this run |
| `10.4` | LocalStack | Configured (Pending live run) | `infrastructure/localstack/compose.yaml` (`apigateway,lambda,iam,logs`) and `terraform fmt -check` passed |
| `10.5` | AWS Sandbox | Deferred to scheduled sandbox session | `infrastructure/terraform/{main,variables,outputs}.tf` ready |
