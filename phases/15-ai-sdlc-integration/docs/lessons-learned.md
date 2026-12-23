# Lessons Learned — AI SDLC Platform Integration (`15-ai-sdlc-integration`)

> **Question answered:** What did practical mock/local platform validation teach us?

1. **Contracts First Decouples Platform Progress From Live Model Providers:** Defining immutable [contracts.py](../src/application/contracts.py) and `EvaluationGate` lets the platform team validate candidate state transitions, S3 artifact integrity, promotion gating, and rollback recovery cleanly while live AI SDLC and Ollama evaluation remain deferred.
2. **State Machine Enforces Invariants Better Than Route-Level Conditionals:** Encoding `ALLOWED_TRANSITIONS` in `state.py` prevents promotion before `approved`, blocks promotion of `rejected` candidates, and catches duplicate requests (`409`) consistently across both direct Python callers and FastAPI endpoints.
3. **Immutable Checksums Must Match Across Build & Verification:** Re-reading canonical S3 artifact bytes (`verify_integrity`) proves storage consistency; rejecting mismatched overwrites prevents silent drift.
4. **Reason-Code Consistency Between Promotion & Rollback:** Ensuring `PromotionManager` normalizes failed-promotion rollback reason codes (`PROMOTION_FAILED_ROLLED_BACK`) keeps run state history and `PromotionRecord` audit entries unambiguous.
