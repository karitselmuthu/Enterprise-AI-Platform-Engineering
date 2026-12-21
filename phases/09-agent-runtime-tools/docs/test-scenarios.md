# Test Scenarios Catalogue — Phase 09

| ID | Category | Scenario | Expected Outcome | Test File |
| :--- | :--- | :--- | :--- | :--- |
| `SC-01` | Unit | Settings bounds, unknown/bad tool schema, DynamoDB save | Rejects bad configs/args cleanly; `put_item` called | `tests/unit/test_registry_and_session_store.py` |
| `SC-02` | Integration | 0-tool, 1-tool, 2-tool runs + approve/reject pause | Clean `COMPLETED`, `AWAITING_APPROVAL`, and `REJECTED` | `tests/integration/test_agent_loop_and_approval.py` |
| `SC-03` | Negative | Bad `AGENT_*` env, bad run payload, `UNKNOWN_TOOL`, `INVALID_TOOL_ARGS` | Fail fast with typed errors (`422` / `FAILED`) | `tests/negative/test_invalid_inputs_and_tools.py` |
| `SC-04` | Edge Case | Repeated identical call (`duplicate_loop`) & `max_steps=2` | Halts with `STOPPED_LOOP_LIMIT` (`DUPLICATE_TOOL_CALL_LIMIT` / `MAX_STEPS_EXCEEDED`) | `tests/edge_cases/test_loop_and_duplicate_bounds.py` |
| `SC-05` | Failure Inj. | Tool timeout, malformed output (after 1 retry), planner 503 outage | `TOOL_TIMEOUT`, `MALFORMED_TOOL_OUTPUT`, `503 MODEL_UNAVAILABLE` | `tests/failure_injection/test_tool_and_planner_faults.py` |
| `SC-06` | Failover | Interrupt paused approval run | Halts in `INTERRUPTED` with `tool_calls_executed == 0` | `tests/failover/test_approval_interrupt_isolation.py` |
| `SC-07` | Recovery | Resume interrupted run after step 1 | Continues step 2+ without re-running `lookup_ticket` | `tests/recovery/test_interrupt_resume_and_recovery.py` |
| `SC-08` | Performance | 15 multi-tool agent runs | P95 latency `< 50 ms` locally | `tests/performance/test_agent_latency.py` |
| `SC-09` | Security | Scripted high-risk `scale_service_replicas` attempt | Forced pause at `AWAITING_APPROVAL` (`0` mutations executed) | `tests/security/test_approval_gate_enforcement.py` |
