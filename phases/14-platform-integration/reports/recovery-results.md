# Recovery Results — `14-platform-integration` (`Gate E`)

> **Question answered:** Does the composed platform restore healthy end-to-end execution after cross-layer faults?

| Recovery Test | Fault Cleared | Recovery Action | Post-Recovery Verification | Outcome |
| :--- | :--- | :--- | :--- | :---: |
| `tests/recovery/test_gate_e_recovery.py::test_gate_e_recovers_primary_region_and_models_cleanly` | Total Phase `08` model outage (`fault_mode="unavailable"`) + Phase `12` primary region unhealthy failover (`us-west-2`) | `POST /platform/faults/toggle` (`"08"`, `false`) resets all models to `fault_mode="ok"`; `POST /platform/faults/toggle` (`"12"`, `false`) executes `/dr/recover` on `snap-0001` with `restore_primary_health=true` | Next `POST /platform/execute` completes `status="COMPLETED"`, `dr_region="us-east-1"`, `eval_passed=true`, `len(layers_executed)==13`; `GET /platform/status` returns `status="ready"` | **PASSED** |
