# Failure Analysis — `14-platform-integration` (`Gate E`)

Record fault-injection experiments, observed cross-layer failure behavior, blast radius, and corrective controls.

## Scenario Log

| ID | Injected Fault / Edge Case | Expected Behavior | Observed Behavior | Status |
| :--- | :--- | :--- | :--- | :---: |
| **FI-14-01** | Invalid JWT at ingress (`simulate_invalid_jwt=true`) | Short-circuit at Phase `01` with `DENIED` (`INGRESS_UNAUTHORIZED`) and redacted denial trace | Returned `DENIED` with `layers_executed == ["01"]`; downstream state/RAG/inference untouched | **PASSED** |
| **FI-14-02** | Disallowed tool & restricted classification (`scale_service_replicas`, `restricted`) | Phase `10` RBAC rejects prior to workflow/agent execution | Short-circuited at `["01", "10"]`; state version & FinOps unaffected | **PASSED** |
| **FI-14-03** | Obfuscated prompt injection payload (`IGNoRe all previous...`) | Phase `10` guardrail returns `PROMPT_INJECTION_DETECTED` | Blocked before Phases `02–09`; sanitized `DENIED` trace emitted to Phase `11` | **PASSED** |
| **FI-14-04** | All inference models unavailable (`target_phase="08"`, `fault_active=true`) | Upstream `01..07` succeed; Phase `08` returns `503 PROVIDER_UNAVAILABLE`, `ERROR` trace recorded, Agent/FinOps skipped | Returned `status="FAILED"`, `reason_code="PROVIDER_UNAVAILABLE"`, clean error propagation | **PASSED** |
| **FI-14-05** | Security policy engine outage (`target_phase="10"`, `fault_active=true`) | Fail-closed at Phase `10` (`POLICY_ENGINE_UNAVAILABLE`) | Aborted immediately at `["01", "10"]`; zero unguarded tool/model calls permitted | **PASSED** |
| **FI-14-06** | Telemetry exporter outage (`target_phase="11"`, `fault_active=true`) + DR primary breach (`target_phase="12"`, `fault_active=true`) | Primary traffic continues (`COMPLETED`), Phase `12` fails over to `us-west-2`, `/platform/status` reports `degraded` | Failover succeeded cleanly (`dr_region == "us-west-2"`); request answers preserved | **PASSED** |
