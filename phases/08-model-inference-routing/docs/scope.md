# Scope — Phase 08

## In Scope
- Provider-neutral `ModelProvider` abstraction (`providers/base.py`), deterministic `MockModelProvider` (`providers/mock_provider.py`), and `BedrockProviderAdapter` (`providers/bedrock_adapter.py`) for AWS Sandbox execution.
- Policy-driven routing (`model_router.py`) matching `task_class`, `preferred_model`, model version pinning, and ordered `fallback_chain`.
- Output token bounding (`max_tokens`), timeout enforcement, malformed-output rejection, and tenant budget guardrails (`402 BUDGET_EXHAUSTED`).
- Grounded RAG synthesis & explicit abstention when Phase 07 signals no relevant context (`rag_answered=false`).
- Usage normalization (`prompt_tokens`, `completion_tokens`, `total_tokens`, `estimated_cost_usd`, `model_version`).

## Out of Scope
- Autonomous multi-step tool execution & loops (deferred to Phase 09 Agent Runtime).
- Runtime PII/prompt-injection guardrails & policy engine (deferred to Phase 10 Security & Governance).
- Live Bedrock token generation in offline CI / LocalStack OSS (validated via `MockModelProvider` locally and gated `BedrockProviderAdapter` for AWS Sandbox).
