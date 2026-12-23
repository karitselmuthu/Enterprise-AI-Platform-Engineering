# Recovery Results — `15-ai-sdlc-integration` (`Gate F`)

> **Question answered:** Can failed promotions and faulted dependencies restore prior known-good state cleanly?

| Test Case | Fault Cleared | Recovery Action & Verification | Outcome |
| :--- | :--- | :--- | :---: |
| `tests/failover/test_candidate_failover.py::test_failed_promotion_automatically_reverts_to_known_good_version` | Failed promotion of `cand-failover-1` | Auto-rollback transitioned run to `rolled_back` (`PROMOTION_FAILED_ROLLED_BACK`) and restored `cand-baseline-v1.0.0` | **PASSED** |
| `tests/recovery/test_candidate_recovery.py::test_promote_good_version_then_recover_from_subsequent_promotion_failure` | Failed promotion of `cand-v1-6-bad` after `cand-v1-5-good` was active, followed by manual rollback | Auto-rollback restored `cand-v1-5-good@prompt-v1.5`; manual `/sdlc/candidates/rollback` restored `cand-baseline-v1.0.0` | **PASSED** |
| `tests/recovery/test_gate_f_recovery.py::test_gate_f_recovers_eval_models_and_primary_region` | Forced `eval`, `08`, and `12` faults | Clearing toggles restored `"ready"`, `us-east-1`, and `"PROMOTED"` | **PASSED** |
