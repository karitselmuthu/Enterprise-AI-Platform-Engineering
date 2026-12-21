# ADR-003: Amazon Bedrock AgentCore Evaluation vs. Local Bounded Agent Runtime

- **Status:** Accepted (Evaluated Option — Deferred Adapter)
- **Phase:** `09-agent-runtime-tools`

## Context

Phase 09 currently implements an isolated, loop-bounded inner reasoning runtime (`src/application/agent_runtime.py`), typed tool registry (`src/application/tool_registry.py`), and `AWAITING_APPROVAL` human-gate pause (`src/handlers/session_store.py`) runnable offline with synthetic tools (`src/tools/synthetic_tools.py`). Amazon Bedrock AgentCore (`bedrock-agentcore`) offers a managed AWS runtime for long-running sessions, memory primitives, and Sandboxed Gateway/Code Interpreter tools.

## Decision

1. **Retain the current local `AgentRuntime`** as the primary reference implementation for Phases 01–13 and local CI/boundary testing (`B-08`, `B-09`, `Gate C`, `B-12`).
2. **Track Amazon Bedrock AgentCore as an evaluated AWS target option:** Do not rewrite Phase 09 modules or introduce heavyweight SDK dependencies locally. If managed AWS runtime execution is selected during **Phase 14+** / **AWS Sandbox** validation, add a thin adapter (e.g., `src/handlers/agentcore_adapter.py`) behind the existing `AgentRuntime` / `planner_fn` contract.

## Consequences

- Zero rework to validated Phase 09 code or offline boundary tests (`17/17` Phase 09 tests remain fast and deterministic).
- Preserves clean substitutability between local Python/Lambda tool execution and managed Bedrock AgentCore hosting when evaluating live AWS runtime ergonomics.
