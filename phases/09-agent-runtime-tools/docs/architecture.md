# Architecture — Phase 09 Agent Runtime and Tool Execution

Phase 09 executes a bounded reasoning loop (`AgentRuntime`, port `8009`) decoupled cleanly from Phase 03 coarse workflow orchestration. Every proposed tool call passes schema validation, duplicate-call protection, and a consequential-action approval gate (`AWAITING_APPROVAL`) before invoking registered synthetic handlers or recording observations into session state.

![Agent Runtime Loop & Approval Flow](diagrams/agent-loop-flow.svg)

![Agent Runtime vs. Workflow Orchestration Boundary](diagrams/agent-architecture-selection.svg)
