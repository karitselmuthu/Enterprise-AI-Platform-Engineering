# Inference & Fallback Flow — Phase 08

1. **Grounding & Budget Pre-Checks:** Validate `InferenceRequest`, enforce tenant cumulative spend cap (`tenant_budget_limit_usd`), and short-circuit safely (`abstained=true`) if upstream RAG reported `rag_answered=false`.
2. **Policy Route Selection:** Resolve ordered candidate list `[primary] + fallback_chain` from `config/routing-policy.yaml` based on `preferred_model` or `task_class`.
3. **Provider Execution & Normalization:** Dispatch prompt + bounded `max_tokens` to `ModelProvider.invoke(...)`; normalize completion text, `model_version`, token counts, and `estimated_cost_usd`.
4. **Controlled Fallback:** If primary fails (`429` throttle, `504` timeout, `503` unavailable, `502` malformed payload) and `allow_fallback=true`, advance to the next approved model and record `fallback_used=true` + `attempt_history`.
