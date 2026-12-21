# Agent Runtime Contract — Phase 09

- **Start Run (`StartAgentRunRequest`):** `tenant_id`, `goal`, optional `max_steps`, `max_tool_calls`, `auto_approve_low_risk` (`true`), optional synthetic `planned_actions` / fault test flags (`simulate_tool_timeout`, `simulate_malformed_tool_output`, `interrupt_after_step`).
- **Run Record (`AgentRunResponse`):**
  - `run_id`, `tenant_id`, `goal`, `status` (`COMPLETED` | `AWAITING_APPROVAL` | `INTERRUPTED` | `REJECTED` | `STOPPED_LOOP_LIMIT` | `FAILED`)
  - `steps_executed`, `tool_calls_executed`, `final_answer`, `pending_action`
  - `trace: list[AgentStepTrace]` (`step_index`, `action_type`, `tool_name`, `args`, `observation`, `status`)
  - `latency_ms`
- **Approval (`ApprovalDecisionRequest`):** `approved: bool`, `reviewer_id: str`, optional `reason: str`.
