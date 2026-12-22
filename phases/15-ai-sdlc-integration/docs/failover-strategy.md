# Failover Strategy — AI SDLC Application Integration (`15-ai-sdlc-integration`)

> **Question answered:** What happens when platform or QA gates fail during Gate F execution?

| Fault Target | Trigger | Failover / Gate Rule | Outcome |
| :--- | :--- | :--- | :--- |
| **QA Evaluation Regression (`eval`)** | `eval_score < 0.70` or `/sdlc/faults/toggle` (`"eval"`, `true`) | Promotion gate blocks before Release workflow (`03`) / event (`05`) / DR snapshot (`12`) | `status="BLOCKED"`, `reason_code="QA_EVAL_REGRESSION_BLOCKED"` |
| **FinOps Monthly Budget (`13`)** | Tenant status becomes `EXCEEDED` on `GET /finops/budgets/{tenant_id}` | Release blocked at QA cost check before promotion | `status="BLOCKED"`, `reason_code="FINOPS_BUDGET_BLOCKED"` |
| **Phase `08` Model Outage** | All routing models disabled (`"08"`, `true`) | `architect` stops with `503 PROVIDER_UNAVAILABLE` + Phase `11` error trace (single-model failure falls back transparently) | `status="FAILED"`, `reason_code="PROVIDER_UNAVAILABLE"` |
| **Phase `10` Policy Engine Outage** | Policy outage toggled (`"10"`, `true`) | Fail-closed at `triage` before accessing RAG, inference, or tools | `status="FAILED"`, `reason_code="POLICY_ENGINE_UNAVAILABLE"` |
| **Phase `11` Exporter + Phase `12` Primary Region** | Exporter outage + `us-east-1` failed probes (`"11"`, `"12"`) | Buffered traces (`11`) + DR failover (`us-west-2`, `12`) keep release execution operational while marking `/sdlc/status` `degraded` | `status="COMPLETED"`, `dr_region="us-west-2"` |
