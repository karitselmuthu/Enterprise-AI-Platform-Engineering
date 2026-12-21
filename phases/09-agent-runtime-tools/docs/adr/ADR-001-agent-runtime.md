# ADR-001: Bounded Local Agent Runtime & Separation from Phase 03 Step Functions

- **Status:** Accepted
- **Context:** Phase 09 README lists `lambda,stepfunctions,dynamodb,logs`, while Phase 03 already implements AWS Step Functions ASL orchestration.
- **Decision:** Run the fine-grained `plan -> validate -> execute -> observe` loop inside a lightweight Python/FastAPI `AgentRuntime` backed by session state (`dynamodb` in LocalStack/AWS), reserving Step Functions exclusively for Phase 03 and cross-layer Phase 14 integration.
- **Trade-offs:** Keeps standalone Phase 09 fast (< 50 ms P95) and within an 8 GB Mac RAM budget while preserving clean checkpoint/resume and `AWAITING_APPROVAL` semantics.
