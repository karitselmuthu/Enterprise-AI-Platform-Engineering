# Step 05 — Architecture (`13-finops`)

![FinOps Cost Attribution & Budget Flow](diagrams/cost-flow.svg)

*Source: [cost-flow.html](diagrams/cost-flow.html)*

1. **Tag Validation:** Verifies `tenant_id`, `workload`, and `environment` on every incoming usage record.
2. **Unit Cost Calculation (`CostService`):** Applies deterministic token (`input_tokens`, `output_tokens`) and compute (`compute_seconds`) rates per model.
3. **Aggregation & Budgets (`BudgetEvaluator`):** Rolls up spend per tenant and model, flags `WARNING` (`>= 80%`) or `EXCEEDED` (`> 100%`), and recommends lower-cost model tiers (`reasoning-pro -> balanced-std`) when approaching caps.
