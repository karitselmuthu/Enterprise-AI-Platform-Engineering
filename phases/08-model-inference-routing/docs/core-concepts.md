# Core Concepts — Phase 08

- **Provider Adapter Abstraction:** Shields business logic from provider-specific schemas (e.g., Bedrock Converse vs. local mocks), normalizing prompts, max tokens, errors, and token counts into one canonical contract.
- **Task-Class Routing & Version Pinning:** Maps workload classes (`classification`, `rag-qa`, `summarization`, `reasoning`) to explicit pinned model versions (`balanced-std@2026-02`) for reproducible behavior.
- **Controlled Fallback Chains:** Limits fallback strictly to approved models defined in `config/routing-policy.yaml` (`reasoning-pro -> balanced-std -> fast-lite`), avoiding unexpected cost blowups or infinite loops.
- **Usage & Cost Normalization:** Computes exact input + output token costs per model pricing table alongside latency (`latency_ms`) and `fallback_used`.
- **Grounded Abstention:** If upstream RAG returns zero matching evidence (`rag_answered=false`), the inference router short-circuits with `abstained=true` and preserves transparency.
