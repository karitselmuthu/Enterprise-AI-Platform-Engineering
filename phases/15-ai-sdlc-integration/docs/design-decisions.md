# Design Decisions — AI SDLC Platform Integration (`15-ai-sdlc-integration`)

> **Question answered:** Why was this architecture selected?

1. **Strict Candidate State Machine Before Side Effects (`state.py`):** Defining `ALLOWED_TRANSITIONS` in code makes premature promotion (`submitted -> promoted` or `rejected -> promoted`) structurally impossible (`InvalidStateTransitionError` -> HTTP `409`), independent of external caller behavior.
2. **Immutable SHA-256 Artifact Manifests (`artifacts.py`):** Computing canonical SHA-256 digests and rejecting mismatched overwrites prevents post-build artifact mutation before evaluation or promotion.
3. **Dual-Mode LocalStack Adapter (`handlers/localstack_clients.py`):** `LocalPlatformAdapter` supports both fast in-memory doubles (`USE_LOCALSTACK=false`) for unit/CI execution and real `boto3` S3/CodeBuild/Logs calls against LocalStack (`USE_LOCALSTACK=true`), keeping the 8 GB Mac footprint bounded.
4. **Code-Owned Work Intake Ordering (`ordering.py` + `ADR-001`):** Deterministic ranking, readiness scoring, and cycle detection live in Python code rather than LLM repair retries ([ADR-001](adr/ADR-001-sdlc-platform-bridge.md)).
5. **Pluggable Synthetic Boundary:** Deferring the live AI SDLC app and Ollama runtime lets [contracts.py](../src/application/contracts.py) stabilize all platform inputs/outputs without blocking Phase 15 progress.
