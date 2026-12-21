# Folder Structure — Phase 09

- `config/runtime-targets.yaml`: Step, tool-call, duplicate-call, and timeout thresholds (`port: 8009`).
- `src/config/settings.py`: `AgentRuntimeSettings` (`PhaseSettings`) and `AgentConfigError`.
- `src/tools/synthetic_tools.py`: Typed input schemas and synthetic tool handlers + fault simulation.
- `src/handlers/`: `session_store.py` (in-memory + DynamoDB session checkpoint adapter) and `planner.py` (default deterministic planner + `planner_fn` hook for Phase 08 `B-08`).
- `src/application/`: `models.py`, `tool_registry.py`, `agent_runtime.py`, `router.py`, `main.py`.
- `infrastructure/`: `terraform/` (`dynamodb`, `logs`, `lambda` execution role) and `localstack/compose.yaml` (`dynamodb,logs,lambda,iam`).
- `fixtures/` & `tests/`: Synthetic task scenarios, tool fixtures, and all 9 test categories.
