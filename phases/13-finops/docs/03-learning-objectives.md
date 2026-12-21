# Step 02 — Learning Objectives (`13-finops`)

- Attribute AI token and runtime costs cleanly to tenants, workloads, and environments.
- Reject untagged usage early (`MISSING_COST_TAGS`) so orphan spend never builds up silently.
- Evaluate multi-tier budget alerts (`OK`, `WARNING >= 80%`, `EXCEEDED > 100%`) and model optimization advice.
- Distinguish what validates deterministically in local Python (`CostService`, `BudgetEvaluator`) vs AWS live billing (`Cost Explorer` / `AWS Budgets`).
