# Recovery Results — `15-ai-sdlc-integration` (`Gate F`)

> **Question answered:** Does Gate F recover cleanly after injected QA, model, telemetry, and DR faults?

| Test Case | Injected Faults Cleared | Recovery Verification | Outcome |
| :--- | :--- | :--- | :---: |
| `tests/recovery/test_gate_f_recovery.py::test_gate_f_recovers_eval_models_and_primary_region` | Forced QA eval regression (`eval`), Phase `08` model outage, Phase `12` primary region failover | Resetting all three via `/sdlc/faults/toggle` (`fault_active=false`) restored `/sdlc/status` to `"ready"`; subsequent `/sdlc/pipeline/execute` completed `PROMOTED` in `us-east-1` with `eval_passed=true` | **PASSED** |
