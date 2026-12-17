# Lessons Learned — Phase 08

1. **Routing by `task_class` + declarative fallback unlocks both FinOps and resilience:** Separating `classification` (`fast-lite`), `rag-qa` (`balanced-std`), and `reasoning` (`reasoning-pro`) cuts routine spend dramatically while guaranteeing fallback continuity during `429`/`504` events.
2. **Boundary enforcement belongs in the service layer (`402` budget & `rag_answered=false`):** Enforcing USD caps and empty-RAG abstention before invoking providers prevents silent overspend and hallucinated fallback answers.
3. **Structured attempt history makes fallbacks auditable:** Recording `[FAILED (PROVIDER_THROTTLED), SUCCEEDED]` per call prepares clean trace attributes for Phase 11 (Observability) and Phase 13 (FinOps).
