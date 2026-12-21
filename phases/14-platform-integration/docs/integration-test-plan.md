# Platform Integration Test Plan — Phase 14 Ledger

This plan defines the 12 phase-boundary test scenarios and 6 integration gates (**Gates A–F**) executed progressively as connected phases complete, then consolidated in **Phase 14 (`14-platform-integration`)** and **Phase 15 (`15-ai-sdlc-integration`)**.

Canonical repository reference: [../../../docs/integration-boundaries.md](../../../docs/integration-boundaries.md)

## 1. Progressive Phase-Boundary Scenarios (`B-01..B-12` — Completed)

| ID | Connected Phases | Scenario | Verification Focus | Status |
| :--- | :--- | :--- | :--- | :---: |
| B-01 | `01 + 02` | Valid vs. unauthorized/invalid request from Gateway to Runtime | Valid reaches runtime; rejected blocked cleanly; `X-Correlation-ID` & error envelope preserved | **Done** |
| B-02 | `02 + 03` | Workflow starts runtime task + failure/timeout simulation | Task execution, bounded retry/exhaustion (`503`), and timeout (`504` -> `TIMED_OUT`) | **Done** |
| B-03 | `03 + 04` | Pause workflow, persist state, restart/resume | Resumes strictly from checkpoint with saved state intact | **Done** |
| B-04 | `03 + 05` | Workflow publishes worker message with duplicate delivery | Redelivery & retries do not duplicate business side effects | **Done** |
| B-05 | `04 + 05` | Interrupt around state write & message acknowledgement | Recovers without losing request or applying side effect twice | **Done** |
| B-06 | `04 + 06` | Update stored data, then fetch via cache | Cache invalidation/refresh matches agreed consistency rules | **Done** |
| B-07 | `07 + 08` | Retrieve permitted docs -> model (+ empty retrieval case) | Context, citations, and empty-result behavior follow contract | **Done** |
| B-08 | `08 + 09` | Agent requests model + invokes tool (+ model unavailable) | Model/tool I/O matches contracts; controlled fallback | **Done** |
| B-09 | `09 + 10` | Allowed/disallowed tool calls + unsafe I/O | Policies & runtime guardrails enforce blocks before side effects | **Done** |
| B-10 | `10 + 11` | Inspect records for allowed & denied actions | Events/security decisions traced without credential or secret leaks | **Done** |
| B-11 | `01–11 + 12` | Fail & restore a dependency on a complete request path | End-to-end retry, failover, and recovery behavior succeeds | **Done** |
| B-12 | `08–11 + 13` | Execute mixed models/agents and inspect usage records | Token & compute costs attributed accurately to request/workload | **Done** |

## 2. Gate E Scope Confirmation (Phase 14, Step 01)

What **"full platform integration" (`Gate E`)** must demonstrate locally:

1. **Unified End-to-End Request Flow (`01 -> 10 -> 03/02 -> 04/05/06 -> 07/08/09 -> 10/11/12/13`):**
   - A single authorized request traverses ingress (`01`), policy & prompt safety checks (`10`), workflow/runtime execution (`03`, `02`), persistent state/messaging/cache consistency (`04`, `05`, `06`), grounded RAG (`07`), model routing (`08`), agent tool invocation & approval pause/resume (`09`), output PII/secret redaction (`10`), correlated trace & quality evaluation (`11`), DR checkpointing (`12`), and tenant cost attribution (`13`).
2. **Cross-Layer Deny, Fault & Recovery Consistency:**
   - Security denial (`10`), prompt injection, or budget exhaustion blocks consequential downstream mutations (`04`/`09`) while still emitting redacted audit/telemetry traces (`11`) and preserving idempotency (`05`).
   - Dependency failure injection (`08` primary model or `12` primary region) triggers deterministic fallback/failover and restores cleanly within RTO/RPO without corrupting state (`04`/`06`).
3. **Environment & Mock Boundary:**
   - **Local CI / `phases/14-platform-integration/tests/`:** Runs all 13 layers in-process using FastAPI `TestClient` + `phase_loader` with deterministic doubles (`MockModelProvider`, `DeterministicEmbedder`, `memory-lru`, synthetic `CostService`).
   - **LocalStack (`apigateway,lambda,stepfunctions,dynamodb,sqs,s3,logs`):** Used optionally in integration deployment checks for Terraform & core AWS SDK storage/queue/workflow wiring (`<= 1024m` RAM).
   - **AWS Sandbox (Separate Validation Step):** Reserved for managed Bedrock, Cognito, OpenSearch, ElastiCache Valkey, GuardDuty Runtime Monitoring, multi-region Route53 failover, and live Cost Explorer/AWS Budgets validation.

## 3. Acceptance Criteria for Gate E Sign-Off

- All `16` existing boundary/gate tests (`B-01..B-12`, `Gates A–D`) continue passing on `main`.
- New Gate E tests inside `phases/14-platform-integration/tests/` verify: (a) happy-path 13-layer correlated request completion, (b) security/guardrail short-circuit across layers, (c) cross-layer failover/recovery & state/cache consistency, and (d) FinOps + Observability completeness with zero leaked credentials.
- Clean `./scripts/validate-repo-structure.sh` and `./scripts/devsecops-scan.sh --phase 14-platform-integration`.
- **Gate F (`15-ai-sdlc-integration`)** remains queued for Phase 15.
