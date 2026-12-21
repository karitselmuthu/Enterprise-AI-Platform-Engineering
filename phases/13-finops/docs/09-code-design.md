# Step 08 — Code Design (`13-finops`)

1. `src/config/settings.py` — `FinOpsSettings`, `PhaseSettings`, `FinOpsConfigError`, `load_finops_settings`.
2. `src/application/models.py` — Cost attribution, budget update, and optimization response schemas with Swagger examples.
3. `src/application/cost_service.py` — Tag enforcement, unit rate computation, tenant/model rollups, and billing outage simulation.
4. `src/application/budget_evaluator.py` — Budget thresholds (`OK`, `WARNING`, `EXCEEDED`) and optimization recommendations.
5. `src/application/router.py` & `main.py` — FastAPI API (`:8013`) and `FinOpsContainer`.
