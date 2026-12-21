# Development Sequence — Phase 09

1. `src/config/settings.py` — Load runtime bounds and validate targets.
2. `src/application/models.py` — Agent run, step trace, approval, and metrics schemas.
3. `src/tools/synthetic_tools.py` — Typed schemas & deterministic handlers.
4. `src/application/tool_registry.py` — Argument validation, timeout, and malformed output guards.
5. `src/handlers/session_store.py` & `planner.py` — Run state persistence + pluggable planner hook.
6. `src/application/agent_runtime.py` — Bounded loop, duplicate circuit breaker, pause/approve/resume.
7. `src/application/router.py` & `main.py` — FastAPI routes, OpenAPI summaries, probes, metrics.
