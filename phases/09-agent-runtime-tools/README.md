# Phase 09 — Agent Runtime and Tool Execution

**Branch:** `phase/09-agent-runtime-tools` · **Service Port:** `8009` · **Local Testing:** [LOCAL_TESTING.md](LOCAL_TESTING.md)

## Overview

Phase 09 implements a bounded iterative **Agent Runtime & Typed Tool Execution** service (`09-agent-runtime-tools`) featuring strict Pydantic tool contracts (`lookup_ticket`, `calculate_sla_credit`, consequential `scale_service_replicas`), step/tool-call/duplicate-call circuit breakers, retryable timeout/malformed tool error handling, checkpoint interrupt/resume recovery, and human-in-the-loop approval pauses (`AWAITING_APPROVAL`).

### Step 06 Finding — Separation from Phase 03 Step Functions

The Phase 09 scaffold README lists `lambda, stepfunctions, dynamodb, logs` for LocalStack. Step 06 confirms that **Step Functions is NOT needed in standalone Phase 09**: Phase 03 (`03-workflow-orchestration`) already owns durable DAG orchestration via Step Functions, whereas Phase 09 isolates fine-grained `plan -> validate -> approve_or_execute -> observe` loops locally over `dynamodb,logs,lambda,iam` infrastructure.

## Architecture Diagrams (`diagram-design`)

![Agent Runtime Loop & Approval Flow](docs/diagrams/agent-loop-flow.svg)

![Agent Runtime vs. Workflow Orchestration Boundary](docs/diagrams/agent-architecture-selection.svg)

## Quick Validation

```bash
./phases/09-agent-runtime-tools/scripts/smoke-test.sh
./phases/09-agent-runtime-tools/scripts/validate.sh
uv run pytest tests/boundary -v
./scripts/devsecops-scan.sh --phase 09-agent-runtime-tools
```

## Key Deliverables
- [LOCAL_TESTING.md](LOCAL_TESTING.md) — Swagger workflow, parameter bounds, curl, Docker & LocalStack commands
- [ADR-001 Agent Runtime](docs/adr/ADR-001-agent-runtime.md), [ADR-002 Tool Execution](docs/adr/ADR-002-tool-execution.md) & [ADR-003 AgentCore Evaluation](docs/adr/ADR-003-agentcore-evaluation.md)
- [Test Results](reports/test-results.md) & [Phase Assessment](reports/phase-assessment.md)

## Phase 09 Progress Tracker (Steps 01–15)

| Step | Activity | Primary Deliverable | Status |
| :--- | :--- | :--- | :--- |
| `01` | Business problem | [business-problem.md](docs/business-problem.md), [scope.md](docs/scope.md) | **Completed** |
| `02` | Learning objectives | [learning-objectives.md](docs/learning-objectives.md), [core-concepts.md](docs/core-concepts.md) | **Completed** |
| `03` | Functional requirements | [functional-requirements.md](docs/functional-requirements.md), [agent-contract.md](docs/agent-contract.md), `docs/tool-contracts/` | **Completed** |
| `04` | Non-functional requirements | [non-functional-requirements.md](docs/non-functional-requirements.md), [runtime-targets.yaml](config/runtime-targets.yaml) | **Completed** |
| `05` | Architecture & execution flow | [architecture.md](docs/architecture.md), [agent-execution-flow.md](docs/agent-execution-flow.md), `docs/diagrams/*.svg` | **Completed** |
| `06` | Technology selection | [technology-selection.md](docs/technology-selection.md), [ADR-001](docs/adr/ADR-001-agent-runtime.md), [ADR-002](docs/adr/ADR-002-tool-execution.md), [ADR-003](docs/adr/ADR-003-agentcore-evaluation.md) | **Completed** |
| `07` | Folder structure | [folder-structure.md](docs/folder-structure.md) | **Completed** |
| `08` | File-by-file design | [code-design.md](docs/code-design.md), [tool-interface.md](docs/tool-interface.md), [development-sequence.md](docs/development-sequence.md) | **Completed** |
| `09` | Application development | `src/application/{agent_runtime.py,tool_registry.py}`, `src/tools/`, `Dockerfile`, `docker-compose.yaml`, `infrastructure/` | **Completed** |
| `10` | Application execution | [execution-guide.md](docs/execution-guide.md), [execution-results.md](reports/execution-results.md) | **Completed** |
| `11` | Test data & scenarios | `fixtures/`, [test-scenarios.md](docs/test-scenarios.md), [requirements-traceability.csv](reports/requirements-traceability.csv) | **Completed** |
| `12` | Automated testing | `tests/`, [test-results.md](reports/test-results.md), `junit.xml`, `coverage.xml` (`17` passed, `90%` cov) | **Completed** |
| `13` | Edge cases & failure injection | `tests/failure_injection/`, `tests/edge_cases/`, [failure-scenarios.md](docs/failure-scenarios.md), [failure-analysis.md](reports/failure-analysis.md) | **Completed** |
| `14` | Recovery & validation | `tests/recovery/`, `tests/failover/`, [recovery-runbook.md](docs/recovery-runbook.md), [recovery-results.md](reports/recovery-results.md) | **Completed** |
| `15` | Learning assessment | [lessons-learned.md](docs/lessons-learned.md), [known-limitations.md](docs/known-limitations.md), [phase-assessment.md](reports/phase-assessment.md) | **Completed** |
