# Step 06 — Integration Technology Selection (`14-platform-integration`)

- **Local Composition Strategy:** Reuse existing `create_*_app()` FastAPI factories in-process via an isolated `phase_loader` module (`src/handlers/phase_loader.py`) wired inside `PlatformRuntime` (`src/application/platform_runtime.py`). Running in-process via Starlette/FastAPI `TestClient` avoids spinning up `13` concurrent Uvicorn/Docker containers simultaneously (which would exceed an `8 GB` RAM host while still verifying HTTP routes, Pydantic contracts, headers, and HTTP status codes identically).
- **LocalStack Service Alignment:** `infrastructure/localstack/docker-compose.yml` enables `apigateway,lambda,stepfunctions,dynamodb,sqs,s3,logs` (`1024m`), covering core storage/queue/workflow provisioning alongside [main.tf](../infrastructure/terraform/main.tf).
- **Decision Record:** [ADR-001-integration-environment.md](adr/ADR-001-integration-environment.md)
