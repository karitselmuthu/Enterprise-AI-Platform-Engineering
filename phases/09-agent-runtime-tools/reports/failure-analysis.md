# Failure Analysis — Phase 09

| Failure Scenario | Test File | Observed Outcome | Control |
| :--- | :--- | :--- | :--- |
| Tool timeout & malformed output | `test_tool_and_planner_faults.py` | Retries once (`attempts == 2`), then stops safely with `FAILED` (`TOOL_TIMEOUT` / `MALFORMED_TOOL_OUTPUT`) | Bounded `max_tool_retries=1` & elapsed guard |
| Planner dependency unavailable | `test_tool_and_planner_faults.py`, `B-08` | Returns `503 MODEL_UNAVAILABLE` / `PROVIDER_UNAVAILABLE`, `/ready` flips to `503` | Fails fast without mutating tools |
| Unknown tool / bad args | `test_invalid_inputs_and_tools.py` | Rejects cleanly (`FAILED`, `UNKNOWN_TOOL` / `INVALID_TOOL_ARGS`) prior to execution | Strict Pydantic schemas |
| Duplicate call / step limits | `test_loop_and_duplicate_bounds.py` | Halts with `STOPPED_LOOP_LIMIT` (`DUPLICATE_TOOL_CALL_LIMIT` / `MAX_STEPS_EXCEEDED`) | Loop & duplicate circuit breakers |
| Scripted unapproved high-risk tool | `test_approval_gate_enforcement.py` | Halts in `AWAITING_APPROVAL` with `0` mutations executed | Registry `requires_approval=true` policy |
