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
- [ADR-001 Agent Runtime](docs/adr/ADR-001-agent-runtime.md) & [ADR-002 Tool Execution](docs/adr/ADR-002-tool-execution.md)
- [Test Results](reports/test-results.md) & [Phase Assessment](reports/phase-assessment.md)
