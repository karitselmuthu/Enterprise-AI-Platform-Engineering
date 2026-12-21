# Integration Test Results — Phase-Boundary & Gate Ledger

This report tracks Level-2 boundary tests and integration gates as phases are completed, ahead of full Phase 14 consolidation.

## Verified Boundaries & Gates

| ID / Gate | Scope | Test Suite | Latest Result | Evidence Summary |
| :--- | :--- | :--- | :---: | :--- |
| **B-01 (`01 + 02`)** | API Gateway -> Compute Runtime | [test_01_gateway_02_runtime.py](../../../tests/boundary/test_01_gateway_02_runtime.py) | **PASSED** | Unauthorized (`401`) & invalid (`422`) blocked before runtime (`completed_tasks == 0`); authorized forwarded (`202` -> `completed_tasks == 1`); drained runtime surfaces `503`; `X-Correlation-ID` preserved |
| **B-02 (`02 + 03`)** | Compute Runtime -> Workflow Orchestration | [test_02_runtime_03_orchestration.py](../../../tests/boundary/test_02_runtime_03_orchestration.py) | **PASSED** | Happy path `SUCCEEDED` (`completed_tasks == 1`); runtime timeout (`504`) maps cleanly to `TIMED_OUT` with `in_flight_tasks == 0`; drained runtime (`503`) retries `max_retries=2` then `FAILED` (`RETRIES_EXHAUSTED`) |
| **Gate A (`01–03`)** | Request execution across `01 -> 03 -> 02` | [test_gate_a_01_to_03.py](../../../tests/boundary/test_gate_a_01_to_03.py) | **PASSED** | Valid authorized ingress starts Phase 03 workflow, executes Phase 02 runtime task inside `ProcessTask`, returns `202` (`SUCCEEDED`) with `X-Correlation-ID` preserved; unauthorized stops at Phase 01 (`0` workflows, `0` runtime tasks) |
| **B-03 (`03 + 04`)** | Workflow Orchestration -> State & Agent Memory | [test_03_orchestration_04_state.py](../../../tests/boundary/test_03_orchestration_04_state.py) | **PASSED** | Paused workflow checkpoint saved to Phase 04 (`v1`), both services restarted fresh, workflow restored at `next_step_index=2`, completed `SUCCEEDED` (`5/5` steps without duplicate work), and persisted final state (`expected_version=1 -> v2`) |
| **B-04 (`03 + 05`)** | Workflow Orchestration -> Messaging & Events | [test_03_orchestration_05_messaging.py](../../../tests/boundary/test_03_orchestration_05_messaging.py) | **PASSED** | Workflow published `3` duplicate deliveries sharing `idempotency_key`; consumer processed exactly `1` business side effect (`duplicates_prevented == 2`) and workflow completed `SUCCEEDED` |
| **B-05 (`04 + 05`)** | State Management -> Messaging & Events | [test_04_state_05_messaging.py](../../../tests/boundary/test_04_state_05_messaging.py) | **PASSED** | Interrupted consumer after Phase 04 `PUT /state` (`v1`) before Phase 05 ACK; visibility expired, redelivered message skipped duplicate (`DUPLICATE_SKIPPED`), Phase 04 stayed at `version=1` |
| **B-06 (`04 + 06`)** | State Management -> Caching & Performance | [test_04_state_06_caching.py](../../../tests/boundary/test_04_state_06_caching.py) | **PASSED** | Phase 06 warmed `v1` from Phase 04 (`state_reads == 1`); updating Phase 04 to `v2` + cache invalidation triggered cache miss & refresh (`origin_version == 2`, `tier == "gold-v2"`) followed by warm hit |
| **Gate B (`03–06`)** | Workflow data handling (`03 -> 05 -> 04 -> 06`) | [test_gate_b_03_to_06.py](../../../tests/boundary/test_gate_b_03_to_06.py) | **PASSED** | Warm `v1` cached in Phase 06; Phase 03 workflow published `duplicate_count=2` to Phase 05; consumer updated Phase 04 to `v2` once (`duplicates_prevented == 1`) & invalidated Phase 06; next read refreshed cleanly at `v2` |
| **B-07 (`07 + 08`)** | Enterprise RAG -> Model Inference | [test_07_rag_08_inference.py](../../../tests/boundary/test_07_rag_08_inference.py) | **PASSED** | Phase 07 retrieved permitted `sla-tier-gold` passage & citations -> Phase 08 routed to `balanced-std` and preserved citations verbatim; when Phase 07 returned empty `NO_RELEVANT_CHUNKS` (`answered=false`), Phase 08 abstained cleanly (`abstained=true`, `0` tokens) |
| **B-08 (`08 + 09`)** | Model Inference -> Agent Runtime & Tools | [test_08_inference_09_agent.py](../../../tests/boundary/test_08_inference_09_agent.py) | **PASSED** | Phase 09 invoked Phase 08 (`reasoning-pro`), executed `lookup_ticket`, and completed; toggling `reasoning-pro` unavailable failed over smoothly to `balanced-std` so agent still completed; disabling all models surfaced `503 PROVIDER_UNAVAILABLE` cleanly |
| **B-09 (`09 + 10`)** | Agent Runtime -> Security & Governance | [test_09_agent_10_security.py](../../../tests/boundary/test_09_agent_10_security.py) | **PASSED** | `analyst` authorized for `lookup_ticket` in Phase 09 with Phase 10 egress email redaction; disallowed `scale_service_replicas` denied (`TOOL_NOT_PERMITTED`); prompt injection blocked (`PROMPT_INJECTION_DETECTED`) |
| **Gate C (`07–10`)** | AI execution path across `07 -> 08 -> 09 -> 10` | [test_gate_c_07_to_10.py](../../../tests/boundary/test_gate_c_07_to_10.py) | **PASSED** | Permitted request runs Phase 10 input/RBAC check -> Phase 07 grounded retrieval -> Phase 08 inference -> Phase 09 tool execution -> Phase 10 PII redaction (`[REDACTED_EMAIL]`); restricted + injection payload denied early |

## Remaining Boundaries (Queued by Phase)

| ID / Gate | Connected Phases | Unlocked When |
| :--- | :--- | :--- |
| B-10 (`10 + 11`) | Security & Governance + Observability/AgentOps | Phase 11 completion |
| B-11 (`01–11 + 12`) | End-to-end dependency failover & recovery | Phase 12 completion |
| B-12 (`08–11 + 13`), Gate D (`01–13`) | Cost & token attribution across platform | Phase 13 completion |
| Gate E & Gate F | Full platform integration & AI SDLC integration | Phases 14–15 |
