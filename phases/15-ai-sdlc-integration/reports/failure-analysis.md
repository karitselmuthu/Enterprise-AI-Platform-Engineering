# Failure Analysis — `15-ai-sdlc-integration` (`Gate F`)

Record fault-injection and negative experiments across the closed-loop AI SDLC pipeline.

## Scenario Log

| ID | Injected Fault / Adversarial Input | Expected Behavior | Observed Behavior | Status |
| :--- | :--- | :--- | :--- | :---: |
| **FI-15-01** | Prompt injection in untrusted issue description (`SEC-999`) | Phase `10` blocks prior to `architect`/`coder` (`PROMPT_INJECTION_DETECTED`) | Returned `status="DENIED"`, `stages_executed == ["triage"]` | **PASSED** |
| **FI-15-02** | Tampered issue register hash (`expected_register_sha256` mismatch) | Triage stops downstream steps with `REGISTER_TAMPERED` | Returned `status="FAILED"`, `reason_code="REGISTER_TAMPERED"` | **PASSED** |
| **FI-15-03** | Forced QA evaluation regression (`target_phase="eval"`, `fault_active=true`) | Quality gate blocks release before `03`/`05`/`12` | Returned `status="BLOCKED"`, `reason_code="QA_EVAL_REGRESSION_BLOCKED"`, `release_status="BLOCKED"` | **PASSED** |
| **FI-15-04** | FinOps budget cap `monthly_budget_usd=0.0001` exceeded | Cost gate blocks promotion (`FINOPS_BUDGET_BLOCKED`) | Returned `status="BLOCKED"`, `release_status="BLOCKED"` | **PASSED** |
| **FI-15-05** | Total Phase `08` model outage (`"08"`, `true`) & Phase `10` outage (`"10"`, `true`) | Controlled failure without unguarded execution | Returned `FAILED` (`PROVIDER_UNAVAILABLE`, `POLICY_ENGINE_UNAVAILABLE`) | **PASSED** |
| **FI-15-06** | SRE follow-up lacking acceptance criteria drafted as `Start now` | `readiness` keeps `Needs detail`; `ordering.py` demotes to `Needs detail first` | Held out of `approved_scope` (`in_approved_scope == False`) | **PASSED** |
