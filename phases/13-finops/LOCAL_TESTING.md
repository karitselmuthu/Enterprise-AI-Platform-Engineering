# Local Testing Guide — Phase 13 (`13-finops`)

## 1. Safe Execution Order

1. `GET /health` & `GET /ready`
2. `POST /finops/budgets` -> configure monthly tenant limit (`monthly_budget_usd`).
3. `POST /finops/usage` -> attribute token (`input_tokens`, `output_tokens`) and compute usage (`compute_seconds`) with `tenant_id`, `workload`, `environment`.
4. `GET /finops/budgets/{tenant_id}` -> check utilization (`OK`, `WARNING >= 80%`, `EXCEEDED > 100%`) and optimization hints.
5. `GET /finops/summary` -> inspect tenant and model spend rollup.
6. *(Fault Injection)* `POST /finops/admin/toggle-outage` (`{"outage": true}` -> `503`, then restore `false`).
