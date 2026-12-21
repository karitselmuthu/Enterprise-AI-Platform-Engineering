# Platform Integration Test Plan — Phase 14 Ledger

This plan defines the 12 phase-boundary test scenarios and 6 integration gates (**Gates A–F**) executed progressively as connected phases complete, then consolidated in full during **Phase 14 (`14-platform-integration`)** and **Phase 15 (`15-ai-sdlc-integration`)**.

Canonical repository reference: [../../../docs/integration-boundaries.md](../../../docs/integration-boundaries.md)

## 1. Progressive Phase-Boundary Scenarios

| ID | Connected Phases | Scenario | Verification Focus | Target Phase |
| :--- | :--- | :--- | :--- | :---: |
| B-01 | `01 + 02` | Valid vs. unauthorized/invalid request from Gateway to Runtime | Valid reaches runtime; rejected blocked cleanly; `X-Correlation-ID` & error envelope preserved | Phase 02 (`Done`) |
| B-02 | `02 + 03` | Workflow starts runtime task + failure/timeout simulation | Task execution, bounded retry/exhaustion (`503`), and timeout (`504` -> `TIMED_OUT`) | Phase 03 (`Done`) |
| B-03 | `03 + 04` | Pause workflow, persist state, restart/resume | Resumes strictly from checkpoint with saved state intact | Phase 04 (`Done`) |
| B-04 | `03 + 05` | Workflow publishes worker message with duplicate delivery | Redelivery & retries do not duplicate business side effects | Phase 05 (`Done`) |
| B-05 | `04 + 05` | Interrupt around state write & message acknowledgement | Recovers without losing request or applying side effect twice | Phase 05 (`Done`) |
| B-06 | `04 + 06` | Update stored data, then fetch via cache | Cache invalidation/refresh matches agreed consistency rules | Phase 06 (`Done`) |
| B-07 | `07 + 08` | Retrieve permitted docs -> model (+ empty retrieval case) | Context, citations, and empty-result behavior follow contract | Phase 08 (`Done`) |
| B-08 | `08 + 09` | Agent requests model + invokes tool (+ model unavailable) | Model/tool I/O matches contracts; controlled fallback | Phase 09 (`Done`) |
| B-09 | `09 + 10` | Allowed/disallowed tool calls + unsafe I/O | Policies & runtime guardrails enforce blocks before side effects | Phase 10 (`Done`) |
| B-10 | `10 + 11` | Inspect records for allowed & denied actions | Events/security decisions traced without credential or secret leaks | Phase 11 (`Done`) |
| B-11 | `01–11 + 12` | Fail & restore a dependency on a complete request path | End-to-end retry, failover, and recovery behavior succeeds | Phase 12 (`Done`) |
| B-12 | `08–11 + 13` | Execute mixed models/agents and inspect usage records | Token & compute costs attributed accurately to request/workload | Phase 13 (`Done`) |

## 2. Integration Gates (A–F)

- **Gate A (`01–03` — Request execution, `Done`):** Valid request flows `01 API Gateway -> 03 Workflow Orchestration -> 02 Compute Runtime` to completion; unauthorized calls fail at `01`.
- **Gate B (`03–06` — Workflow data handling, `Done`):** State, messages, and cache remain consistent across retries and interruptions.
- **Gate C (`07–10` — AI execution path, `Done`):** Grounded retrieval reaches model & agent with runtime guardrails and tool permissions enforced.
- **Gate D (`01–13` — Platform-wide controls, `Done`):** Tracing, evaluation, recovery, and cost attribution across connected components.
- **Gate E (Full platform integration):** Complete cross-layer suite inside `phases/14-platform-integration/tests/`, combining existing `tests/boundary/` harnesses with targeted **AWS Sandbox checks** where real managed-service behavior matters (keeping local validation cleanly separated from live AWS checks).
- **Gate F (AI SDLC integration):** Full AI SDLC application & business-specific failure validation in Phase 15.
