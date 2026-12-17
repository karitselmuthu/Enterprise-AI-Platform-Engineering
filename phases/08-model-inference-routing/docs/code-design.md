# Code Design — Phase 08

- `settings.py`: Parses both `inference-targets.yaml` and `routing-policy.yaml` with `INF_*` env overrides; verifies fallback targets exist in model registry.
- `providers/base.py`: Defines `ProviderInvokeInput`, `ProviderRawResult`, and typed `ProviderError` (`429`, `502`, `503`, `504`).
- `providers/mock_provider.py`: Tracks per-model fault modes (`ok`, `unavailable`, `throttled`, `timeout`, `malformed`), generates deterministic grounded or standard completions, enforces output token caps, and reports prompt/completion tokens.
- `model_router.py`: Resolves ordered candidate list (`primary` + `fallback_chain`), executes bounded retries across fallback models, tracks `attempt_history` & `fallback_reason`.
- `inference_service.py`: Enforces tenant budget caps (`402`), handles RAG abstention (`rag_answered=false`), tracks cumulative USD spend & token metrics.
