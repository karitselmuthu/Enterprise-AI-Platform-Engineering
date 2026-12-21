# Agent Execution Flow — Phase 09

1. **Receive & Initialize Run:** Create `AgentRunRecord` in `AgentSessionStore`, enforce loop bounds (`max_steps`, `max_tool_calls`).
2. **Plan Next Action:** Ask planner (`planner_fn` or synthetic script) for either `FINAL_ANSWER` or `CALL_TOOL(tool_name, args)`.
3. **Validate & Loop Guard:** Verify `tool_name` exists in `ToolRegistry`, validate `args` with strict Pydantic models, and check `(tool_name, args)` against `max_duplicate_tool_calls`.
4. **Approval Pause Gate:** If `tool_spec.requires_approval` is true, persist `pending_action` and transition to `AWAITING_APPROVAL`; operator approval executes the action and continues, whereas rejection finishes as `REJECTED`.
5. **Execute Tool & Observe:** Enforce `tool_timeout_seconds`, validate non-empty structured output, retry transient failures up to `max_tool_retries`, append observation to `trace`, and iterate until `COMPLETED` or bounded stop.
