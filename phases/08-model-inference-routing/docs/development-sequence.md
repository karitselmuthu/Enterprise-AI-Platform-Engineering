# Development Sequence — Phase 08

1. `src/config/settings.py` — YAML + env configuration and routing policy validation.
2. `src/application/models.py` — Pydantic request/response contracts with Swagger examples.
3. `src/providers/base.py`, `mock_provider.py`, `bedrock_adapter.py` — Provider protocol and adapters.
4. `src/handlers/ssm_policy_adapter.py` — SSM routing policy fetch adapter.
5. `src/application/model_router.py` — Ordered model selection and fallback orchestrator.
6. `src/application/inference_service.py` — Budget enforcement, RAG abstention, usage/cost calculation.
7. `src/application/router.py` & `main.py` — FastAPI routes, OpenAPI docs, health/ready probes, metrics.
