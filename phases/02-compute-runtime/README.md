# Phase 02: Compute and Runtime

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Build independently deployable, scalable and recoverable workloads.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/02-compute-runtime`
- **Primary Runtime Target:** Containerized Python Service (ECS with Fargate alignment); AWS Lambda evaluated as alternative
- **Confirmed LocalStack Services:** `ecs,ecr,logs`
- **Local testing guide:** [LOCAL_TESTING.md](LOCAL_TESTING.md)
- **Validate phase:** `make phase-validate PHASE=02-compute-runtime`
- **Cleanup:** `make phase-destroy PHASE=02-compute-runtime`

## Architecture Diagrams

![Process and Container Runtime Lifecycle](docs/diagrams/runtime-lifecycle.svg)

*Source: [runtime-lifecycle.html](docs/diagrams/runtime-lifecycle.html) · [Local Runtime](docs/diagrams/local-runtime.svg) · [AWS ECS Fargate](docs/diagrams/aws-ecs-runtime.svg)*

## Phase 02 Progress Tracker (Steps 01–15)

| Step | Activity | Primary Deliverable | Status |
| :--- | :--- | :--- | :--- |
| `01` | Business problem | [business-problem.md](docs/business-problem.md), [scope.md](docs/scope.md) | **Completed** |
| `02` | Learning objectives | [learning-objectives.md](docs/learning-objectives.md), [core-concepts.md](docs/core-concepts.md) | **Completed** |
| `03` | Functional requirements | [functional-requirements.md](docs/functional-requirements.md), [acceptance-criteria.md](docs/acceptance-criteria.md) | **Completed** |
| `04` | Non-functional requirements | [non-functional-requirements.md](docs/non-functional-requirements.md), [runtime-targets.yaml](config/runtime-targets.yaml) | **Completed** |
| `05` | Architecture & runtime flow | [architecture.md](docs/architecture.md), [runtime-lifecycle.md](docs/runtime-lifecycle.md), `docs/diagrams/*.svg` | **Completed** |
| `06` | Technology selection | [technology-selection.md](docs/technology-selection.md), [ADR-001](docs/adr/ADR-001-runtime-choice.md) | **Completed** |
| `07` | Folder structure | [folder-structure.md](docs/folder-structure.md) | **Completed** |
| `08` | File-by-file design | [code-design.md](docs/code-design.md), [development-sequence.md](docs/development-sequence.md) | **Completed** |
| `09` | Application development | `src/`, `Dockerfile`, `docker-compose.yaml`, `infrastructure/`, `.env.example` | **Completed** |
| `10` | Application execution | [execution-guide.md](docs/execution-guide.md), [execution-results.md](reports/execution-results.md) | **Completed** |
| `11` | Test data & scenarios | `fixtures/`, [test-scenarios.md](docs/test-scenarios.md), [requirements-traceability.csv](reports/requirements-traceability.csv) | **Completed** |
| `12` | Automated testing | `tests/`, [test-results.md](reports/test-results.md), `junit.xml`, `coverage.xml` (`16` passed, `95%` cov) | **Completed** |
| `13` | Failure injection | `tests/failure-injection/`, `tests/edge-case/`, [failure-scenarios.md](docs/failure-scenarios.md), [failure-analysis.md](reports/failure-analysis.md) | **Completed** |
| `14` | Recovery & validation | `tests/recovery/`, `tests/failover/`, [recovery-runbook.md](docs/recovery-runbook.md), [recovery-results.md](reports/recovery-results.md), [failover-results.md](reports/failover-results.md) | **Completed** |
| `15` | Learning assessment | [lessons-learned.md](docs/lessons-learned.md), [known-limitations.md](docs/known-limitations.md), [phase-assessment.md](reports/phase-assessment.md) | **Completed** |
