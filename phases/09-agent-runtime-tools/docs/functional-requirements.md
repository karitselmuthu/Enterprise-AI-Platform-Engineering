# Functional Requirements — Phase 09

| ID | Requirement | Endpoint / Module | Acceptance Condition |
| :--- | :--- | :--- | :--- |
| `FR-001` | List registered synthetic tools & schemas | `GET /tools` | Exposes tool names, risk tiers, and approval flags |
| `FR-002` | Execute direct no-tool & single/multi-tool tasks | `POST /agent/runs` | Runs bounded loop cleanly and reaches `COMPLETED` |
| `FR-003` | Validate tool names & Pydantic arguments | `ToolRegistry.validate_and_execute` | Rejects unknown tools and bad arg types/ranges without crashing |
| `FR-004` | Enforce step, tool-call & duplicate-call limits | `AgentRuntime` | Stops cleanly with `STOPPED_LOOP_LIMIT` / `STOPPED_DUPLICATE_LOOP` |
| `FR-005` | Pause consequential actions for approval | `POST /agent/runs` -> `AWAITING_APPROVAL` | Halts execution prior to `scale_service_replicas`; `approve` executes or rejects |
| `FR-006` | Handle tool timeouts & malformed tool results | `ToolExecutor` | Maps timeout/malformed faults into bounded retry or `FAILED` status |
| `FR-007` | Support run interruption & checkpoint resume | `POST /agent/runs/{id}/interrupt`, `/resume` | Resumes cleanly from saved step index without re-running prior tool calls |
| `FR-008` | Expose run inspection, probes & metrics | `GET /agent/runs/{id}`, `/health`, `/ready`, `/metrics` | Tracks active/completed/paused runs cleanly |
