# Inference & Routing Contracts — Phase 08

- **Request (`InferenceRequest`):**
  - `tenant_id`, `task_class` (`classification` | `summarization` | `rag-qa` | `reasoning`)
  - `prompt`, optional `preferred_model` (`fast-lite` | `balanced-std` | `reasoning-pro`)
  - `max_tokens` (`16..4096`), `allow_fallback` (`bool`, default `true`)
  - Optional RAG grounding fields: `context_chunks: list[str]`, `citations: list[dict]`, `rag_answered: bool | None`
- **Response (`InferenceResponse`):**
  - `request_id`, `tenant_id`, `requested_model`, `routed_model`, `model_version`, `provider_name`
  - `output_text`, `abstained`, `abstention_reason`, `citations`
  - `fallback_used`, `fallback_reason`, `attempt_history`
  - `usage`: `prompt_tokens`, `completion_tokens`, `total_tokens`, `estimated_cost_usd`
  - `latency_ms`
