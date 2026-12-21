# Code Design — Phase 09

- `settings.py`: Validates `max_steps > 0`, `max_tool_calls >= 0`, `max_duplicate_tool_calls > 0`, and `tool_timeout_seconds > 0`.
- `tool_registry.py`: Validates tool existence (`UNKNOWN_TOOL`), Pydantic argument schema (`INVALID_TOOL_ARGS`), execution timeout (`TOOL_TIMEOUT`), and response structure (`MALFORMED_TOOL_OUTPUT`), returning normalized `ToolResult`.
- `session_store.py`: Persists `AgentRunState` cleanly across pause (`AWAITING_APPROVAL`), `INTERRUPTED`, and restart recovery; supports optional boto3 DynamoDB adapter.
- `agent_runtime.py`: Orchestrates step iteration, duplicate-call circuit breaking, approval pauses, interrupt/resume continuation, and clean stop states.
