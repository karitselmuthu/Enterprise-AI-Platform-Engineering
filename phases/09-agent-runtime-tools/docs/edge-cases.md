# Edge Cases — Phase 09

1. **Duplicate tool-call oscillation:** Tracks `{tool_name}:{sorted_args_json}` across iterations; exceeding `max_duplicate_tool_calls` breaks infinite planner loops with `STOPPED_LOOP_LIMIT` (`DUPLICATE_TOOL_CALL_LIMIT`).
2. **Low `max_steps` / `max_tool_calls` boundary:** Reaching `steps_executed >= max_steps` before `FINAL_ANSWER` stops cleanly with `MAX_STEPS_EXCEEDED`.
3. **Resuming after step interruption:** `resume_run()` resumes directly from `steps_executed` and preserves earlier trace observations so already-completed tool calls never duplicate.
4. **Scripted plan bypass attempt on high-risk tool:** Even when `planned_steps` explicitly schedules `scale_service_replicas`, `ToolRegistry` enforces `requires_approval=true` before invoking the handler.
