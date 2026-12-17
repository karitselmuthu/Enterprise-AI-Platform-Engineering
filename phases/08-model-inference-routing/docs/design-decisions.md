# Design Decisions — Phase 08

1. **Provider-neutral contract (`ModelProvider` protocol):** Ensures callers never parse Bedrock-specific JSON payloads directly and lets local/CI tests substitute `MockModelProvider` cleanly.
2. **Short-circuit abstention when `rag_answered=false`:** Refusing to synthesize when Phase 07 returns zero evidence saves inference spend and enforces grounded RAG behavior (`B-07`).
3. **Log prompt redaction (`redact_prompt_in_logs=true`):** Inference logs emit token counts, model version, and cost without dumping raw prompts or sensitive RAG context.
