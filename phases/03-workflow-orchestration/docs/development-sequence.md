# Development Sequence — Phase 03 (Workflow Orchestration)

| Order | File | Purpose |
| :---: | :--- | :--- |
| 01 | `workflows/service-request.asl.json` | Canonical Amazon States Language definition |
| 02 | `config/workflow-targets.yaml` & `src/config/settings.py` | Runtime limits and fail-fast YAML/env loader |
| 03 | `src/application/models.py` | Request/response models with Swagger examples |
| 04 | `src/handlers/state_store.py` | Checkpoints, idempotency, and transition history |
| 05 | `src/handlers/task_handlers.py` | Simulated step handlers & fault/failover behavior |
| 06 | `src/handlers/orchestrator.py` | Retry, timeout, pause/resume orchestration loop |
| 07 | `src/handlers/stepfunctions_adapter.py` | `boto3` Step Functions bridge for LocalStack/AWS |
| 08 | `src/application/router.py` & `main.py` | FastAPI control plane and lifespan wiring |
