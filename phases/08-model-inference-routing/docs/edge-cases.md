# Edge Cases — Phase 08

1. **Token capacity upgrade fallback:** When a request asks for `preferred_model="fast-lite"` (limit `2048`) alongside `max_tokens=3000`, `ModelRouter` cleanly records `MAX_TOKENS_EXCEEDED` on `fast-lite` and routes to `balanced-std` (`4096`) when `allow_fallback=true`, or returns `422` when `allow_fallback=false`.
2. **Duplicate candidate prevention on `preferred_model`:** If `preferred_model` matches an entry inside `fallback_chain`, candidate ordering deduplicates cleanly so a failing model is never retried identically without purpose.
3. **Output bounding:** Completions never exceed `max_tokens` even when prompt + context snippets are long.
4. **Upstream RAG abstention (`rag_answered=false`):** Bypasses LLM invocation cleanly, returning `abstained=true` at `$0.00` spend.
