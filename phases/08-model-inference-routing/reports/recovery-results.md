# Recovery Results — Phase 08

- **Provider restoration (`test_provider_restoration.py`):** Injecting `timeout` on `reasoning-pro` routed traffic smoothly to `balanced-std` (`fallback_used=true`). Restoring `reasoning-pro` to `"fault_mode": "ok"` returned `/ready` to `available_models: "3"` and restored subsequent `reasoning` calls directly to `reasoning-pro` (`fallback_used=false`).
- **RAG abstention recovery (`B-07`):** When Phase 07 returned empty retrieval (`answered=false`), Phase 08 abstained cleanly (`abstained=true`, `0` tokens) rather than hallucinating; when Phase 07 supplied permitted context + citations, Phase 08 routed to `balanced-std` and preserved citations verbatim.
