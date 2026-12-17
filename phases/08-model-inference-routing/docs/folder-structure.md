# Folder Structure — Phase 08

- `config/`: `inference-targets.yaml` (budgets/ports/timeouts) and `routing-policy.yaml` (model registry & task routes).
- `src/config/settings.py`: `InferenceSettings` (`PhaseSettings`), `RoutingPolicy`, `ModelSpec`, `InferenceConfigError`.
- `src/providers/`: `base.py` (`ModelProvider`, `ProviderError`), `mock_provider.py`, `bedrock_adapter.py`.
- `src/application/`: `models.py`, `model_router.py`, `inference_service.py`, `router.py`, `main.py`.
- `src/handlers/`: `ssm_policy_adapter.py` (SSM routing override helper aligned with LocalStack `ssm`).
- `infrastructure/`: `terraform/` (`ssm`, `logs`, scoped `bedrock:InvokeModel` IAM) and `localstack/compose.yaml` (`ssm,logs,iam`).
- `fixtures/` & `tests/`: Request/provider fixtures + all 9 test categories.
