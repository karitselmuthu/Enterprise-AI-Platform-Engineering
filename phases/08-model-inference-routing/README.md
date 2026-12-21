# Phase 08 — Model Inference and Intelligent Routing

**Branch:** `phase/08-model-inference-routing` · **Service Port:** `8008` · **Local Testing:** [LOCAL_TESTING.md](LOCAL_TESTING.md)

## Overview

Phase 08 implements a provider-neutral **Model Inference & Intelligent Routing** service (`08-model-inference-routing`) supporting task-class routing (`classification`, `summarization`, `rag-qa`, `reasoning`), version pinning, approved fallback chains on `429`/`502`/`503`/`504`, tenant USD budget enforcement, normalized token/cost accounting, and grounded RAG abstention (`B-07`).

### Step 06 Finding — LocalStack vs. Mock Provider

The Phase 08 README lists `bedrock, ssm, logs` for LocalStack:
- **`ssm` and `logs` (plus `iam`)** run in LocalStack Community (`3.8`) and store dynamic routing parameter overrides plus telemetry logs.
- **`bedrock` (`bedrock-runtime`)** is not supported in LocalStack OSS. Local/CI execution therefore runs `MockModelProvider` (`fast-lite`, `balanced-std`, `reasoning-pro`) with full fault injection (`unavailable`, `throttled`, `timeout`, `malformed`), while `BedrockProviderAdapter` encapsulates `boto3("bedrock-runtime")` cleanly for AWS Sandbox testing.

## Architecture Diagrams (`diagram-design`)

![Inference Routing Flow](docs/diagrams/inference-routing-flow.svg)

![Inference Architecture & LocalStack Mapping](docs/diagrams/inference-architecture-selection.svg)

## Quick Validation

```bash
./phases/08-model-inference-routing/scripts/smoke-test.sh
./phases/08-model-inference-routing/scripts/validate.sh
uv run pytest tests/boundary -v
./scripts/devsecops-scan.sh --phase 08-model-inference-routing
```

## Key Deliverables
- [LOCAL_TESTING.md](LOCAL_TESTING.md) — Swagger order, parameter constraints, curl, and Docker/LocalStack usage
- [ADR-001 Model Provider](docs/adr/ADR-001-model-provider.md) & [ADR-002 Routing Policy](docs/adr/ADR-002-routing-policy.md)
- [Test Results](reports/test-results.md) & [Phase Assessment](reports/phase-assessment.md)

## Phase 08 Progress Tracker (Steps 01–15)

| Step | Activity | Primary Deliverable | Status |
| :--- | :--- | :--- | :--- |
| `01` | Business problem | [business-problem.md](docs/business-problem.md), [scope.md](docs/scope.md) | **Completed** |
| `02` | Learning objectives | [learning-objectives.md](docs/learning-objectives.md), [core-concepts.md](docs/core-concepts.md) | **Completed** |
| `03` | Functional requirements | [functional-requirements.md](docs/functional-requirements.md), [inference-contract.md](docs/inference-contract.md), [routing-policy.yaml](config/routing-policy.yaml) | **Completed** |
| `04` | Non-functional requirements | [non-functional-requirements.md](docs/non-functional-requirements.md), [inference-targets.yaml](config/inference-targets.yaml) | **Completed** |
| `05` | Architecture & request flow | [architecture.md](docs/architecture.md), [inference-flow.md](docs/inference-flow.md), `docs/diagrams/*.svg` | **Completed** |
| `06` | Technology selection | [technology-selection.md](docs/technology-selection.md), [ADR-001](docs/adr/ADR-001-model-provider.md), [ADR-002](docs/adr/ADR-002-routing-policy.md) | **Completed** |
| `07` | Folder structure | [folder-structure.md](docs/folder-structure.md) | **Completed** |
| `08` | File-by-file design | [code-design.md](docs/code-design.md), [provider-interface.md](docs/provider-interface.md), [development-sequence.md](docs/development-sequence.md) | **Completed** |
| `09` | Application development | `src/application/{inference_service.py,model_router.py}`, `src/handlers/`, `Dockerfile`, `docker-compose.yaml`, `infrastructure/` | **Completed** |
| `10` | Application execution | [execution-guide.md](docs/execution-guide.md), [execution-results.md](reports/execution-results.md) | **Completed** |
| `11` | Test data & scenarios | `fixtures/`, [test-scenarios.md](docs/test-scenarios.md), [requirements-traceability.csv](reports/requirements-traceability.csv) | **Completed** |
| `12` | Automated testing | `tests/`, [test-results.md](reports/test-results.md), `junit.xml`, `coverage.xml` (`17` passed, `95%` cov) | **Completed** |
| `13` | Edge cases & failure injection | `tests/failure_injection/`, `tests/edge_cases/`, [failure-scenarios.md](docs/failure-scenarios.md), [failure-analysis.md](reports/failure-analysis.md) | **Completed** |
| `14` | Recovery & validation | `tests/recovery/`, `tests/failover/`, [recovery-runbook.md](docs/recovery-runbook.md), [recovery-results.md](reports/recovery-results.md) | **Completed** |
| `15` | Learning assessment | [lessons-learned.md](docs/lessons-learned.md), [known-limitations.md](docs/known-limitations.md), [cost-analysis.md](docs/cost-analysis.md), [phase-assessment.md](reports/phase-assessment.md) | **Completed** |
