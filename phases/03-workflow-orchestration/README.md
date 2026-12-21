# Phase 03: Workflow Orchestration

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Enable controlled execution, retries, checkpoints, pause and resume.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## State Machine Overview

![Workflow State Machine](docs/diagrams/workflow-state-machine.svg)

Source: [workflow-state-machine.html](docs/diagrams/workflow-state-machine.html) · [Architecture Docs](docs/architecture.md)

## Quick Links

- **Local Testing & Swagger Inputs:** [LOCAL_TESTING.md](LOCAL_TESTING.md) (Port `8003`, Swagger UI `/docs`)
- **State Machine Contract:** [workflows/service-request.asl.json](workflows/service-request.asl.json) · [workflow-state-contract.md](docs/workflow-state-contract.md)
- **Phase Assessment:** [reports/phase-assessment.md](reports/phase-assessment.md) · [reports/test-results.md](reports/test-results.md)

## Scope & Validation Commands

- **Branch:** `phase/03-workflow-orchestration`
- **LocalStack Services:** `stepfunctions,lambda,logs,iam`
- **Smoke test:** `./phases/03-workflow-orchestration/scripts/smoke-test.sh`
- **Validate phase:** `make phase-validate PHASE=03-workflow-orchestration`
- **DevSecOps scan:** `./scripts/devsecops-scan.sh --phase 03-workflow-orchestration`
- **Cleanup:** `make phase-destroy PHASE=03-workflow-orchestration`

## Phase 03 Progress Tracker (Steps 01–15)

| Step | Activity | Primary Deliverable | Status |
| :--- | :--- | :--- | :--- |
| `01` | Business problem | [business-problem.md](docs/business-problem.md), [scope.md](docs/scope.md) | **Completed** |
| `02` | Learning objectives | [learning-objectives.md](docs/learning-objectives.md), [core-concepts.md](docs/core-concepts.md) | **Completed** |
| `03` | Functional requirements | [functional-requirements.md](docs/functional-requirements.md), [acceptance-criteria.md](docs/acceptance-criteria.md) | **Completed** |
| `04` | Non-functional requirements | [non-functional-requirements.md](docs/non-functional-requirements.md), [workflow-targets.yaml](config/workflow-targets.yaml) | **Completed** |
| `05` | Architecture & workflow design | [architecture.md](docs/architecture.md), [workflow-design.md](docs/workflow-design.md), `docs/diagrams/*.svg` | **Completed** |
| `06` | Technology selection | [technology-selection.md](docs/technology-selection.md), [ADR-001](docs/adr/ADR-001-orchestration-engine.md) | **Completed** |
| `07` | Folder structure | [folder-structure.md](docs/folder-structure.md) | **Completed** |
| `08` | File-by-file design | [code-design.md](docs/code-design.md), [workflow-state-contract.md](docs/workflow-state-contract.md), [development-sequence.md](docs/development-sequence.md) | **Completed** |
| `09` | Application development | `src/`, `workflows/service-request.asl.json`, `Dockerfile`, `docker-compose.yaml`, `infrastructure/`, `.env.example` | **Completed** |
| `10` | Application execution | [execution-guide.md](docs/execution-guide.md), [execution-results.md](reports/execution-results.md) | **Completed** |
| `11` | Test data & scenarios | `fixtures/`, [test-scenarios.md](docs/test-scenarios.md), [requirements-traceability.csv](reports/requirements-traceability.csv) | **Completed** |
| `12` | Automated testing | `tests/`, [test-results.md](reports/test-results.md), `junit.xml`, `coverage.xml` (`19` passed, `93%` cov) | **Completed** |
| `13` | Edge cases & failure injection | `tests/failure_injection/`, `tests/edge_cases/`, [failure-scenarios.md](docs/failure-scenarios.md), [failure-analysis.md](reports/failure-analysis.md) | **Completed** |
| `14` | Recovery & validation | `tests/recovery/`, `tests/failover/`, [recovery-runbook.md](docs/recovery-runbook.md), [recovery-results.md](reports/recovery-results.md) | **Completed** |
| `15` | Learning assessment | [lessons-learned.md](docs/lessons-learned.md), [known-limitations.md](docs/known-limitations.md), [phase-assessment.md](reports/phase-assessment.md) | **Completed** |
