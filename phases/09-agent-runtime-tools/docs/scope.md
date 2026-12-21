# Scope — Phase 09

## In Scope
- Bounded iterative agent loop (`max_steps`, `max_tool_calls`, `max_runtime_seconds`, `max_duplicate_calls`).
- Typed tool registry validating tool arguments via strict Pydantic contracts (`lookup_ticket`, `calculate_sla_credit`, `scale_service_replicas`).
- Consequential action governance (`requires_approval=true`) pausing run state at `AWAITING_APPROVAL` until approved (`POST /agent/runs/{run_id}/approve`) or rejected.
- Controlled handling of tool timeout, malformed tool output, unknown tool names, and execution interruption / resume.
- Pluggable `planner_fn` interface allowing standalone synthetic planning locally and Phase 08 model routing integration in Boundary `B-08`.

## Out of Scope
- Multi-service AWS Step Functions ASL orchestration (already built in Phase 03 `03-workflow-orchestration`).
- Enterprise policy/PII runtime guardrails engine (deferred to Phase 10 `10-security-governance`).
- Unsandboxed host shell or live AWS resource mutations from synthetic tools.
