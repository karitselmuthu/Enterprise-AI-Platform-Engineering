# Learning Objectives — Phase 09

- Understand the iterative agent execution loop (`plan -> validate -> execute -> observe`) and explicit stop conditions.
- Understand typed tool schemas (`ToolSpec`), strict argument rejection, and tool result normalization.
- Understand runaway loop protections (`max_steps`, `max_tool_calls`, `max_duplicate_calls`, runtime timeouts).
- Understand human-in-the-loop pause/resume approval workflows for high-risk or state-mutating actions.
- Understand why bounded agent reasoning loops stay decoupled from coarse workflow orchestration (Phase 03).
