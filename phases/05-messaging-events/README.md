# Phase 05: Messaging and Event Processing

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Enable asynchronous communication while preventing duplicate business outcomes.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Event Processing & DLQ Architecture

![Event Processing and DLQ Architecture](docs/diagrams/event-dlq-flow.svg)

Source: [event-dlq-flow.html](docs/diagrams/event-dlq-flow.html) · [Messaging ADR-001](docs/adr/ADR-001-messaging-pattern.md)

## Quick Links

- **Local Testing & Swagger Inputs:** [LOCAL_TESTING.md](LOCAL_TESTING.md) (Port `8005`, Swagger UI `/docs`)
- **Boundary Integration (`B-04` `03 + 05`, `B-05` `04 + 05`):** [test_03_orchestration_05_messaging.py](../../tests/boundary/test_03_orchestration_05_messaging.py) · [test_04_state_05_messaging.py](../../tests/boundary/test_04_state_05_messaging.py)
- **Phase Reports:** [phase-assessment.md](reports/phase-assessment.md) · [test-results.md](reports/test-results.md)

## Scope & Validation Commands

- **Branch:** `phase/05-messaging-events`
- **LocalStack Services:** `sqs,logs,iam` (SNS/EventBridge evaluated in [ADR-001](docs/adr/ADR-001-messaging-pattern.md))
- **Smoke test:** `./phases/05-messaging-events/scripts/smoke-test.sh`
- **Validate phase:** `make phase-validate PHASE=05-messaging-events`
- **Boundary suite (`B-04` & `B-05`):** `make test-boundary`
- **DevSecOps scan:** `./scripts/devsecops-scan.sh --phase 05-messaging-events`
- **Cleanup:** `make phase-destroy PHASE=05-messaging-events`

## Phase 05 Progress Tracker (Steps 01–15)

| Step | Activity | Primary Deliverable | Status |
| :--- | :--- | :--- | :--- |
| `01` | Business problem | [business-problem.md](docs/business-problem.md), [scope.md](docs/scope.md) | **Completed** |
| `02` | Learning objectives | [learning-objectives.md](docs/learning-objectives.md), [core-concepts.md](docs/core-concepts.md) | **Completed** |
| `03` | Functional requirements | [functional-requirements.md](docs/functional-requirements.md), [message-contracts.md](docs/message-contracts.md) | **Completed** |
| `04` | Non-functional requirements | [non-functional-requirements.md](docs/non-functional-requirements.md), [messaging-targets.yaml](config/messaging-targets.yaml) | **Completed** |
| `05` | Architecture & event flow | [architecture.md](docs/architecture.md), [event-flow.md](docs/event-flow.md), `docs/diagrams/*.svg` | **Completed** |
| `06` | Technology selection | [technology-selection.md](docs/technology-selection.md), [ADR-001](docs/adr/ADR-001-messaging-pattern.md) | **Completed** |
| `07` | Folder structure | [folder-structure.md](docs/folder-structure.md) | **Completed** |
| `08` | File-by-file design | [code-design.md](docs/code-design.md), [message-contracts.md](docs/message-contracts.md), [development-sequence.md](docs/development-sequence.md) | **Completed** |
| `09` | Application development | `src/application/{publisher.py,consumer.py}`, `Dockerfile`, `docker-compose.yaml`, `infrastructure/` | **Completed** |
| `10` | Application execution | [execution-guide.md](docs/execution-guide.md), [execution-results.md](reports/execution-results.md) | **Completed** |
| `11` | Test data & scenarios | `fixtures/`, [test-scenarios.md](docs/test-scenarios.md), [requirements-traceability.csv](reports/requirements-traceability.csv) | **Completed** |
| `12` | Automated testing | `tests/`, [test-results.md](reports/test-results.md), `junit.xml`, `coverage.xml` (`14` passed, `92%` cov) | **Completed** |
| `13` | Edge cases & failure injection | `tests/failure_injection/`, `tests/edge_cases/`, [failure-scenarios.md](docs/failure-scenarios.md), [failure-analysis.md](reports/failure-analysis.md) | **Completed** |
| `14` | Recovery & validation | `tests/recovery/`, `tests/failover/`, [recovery-runbook.md](docs/recovery-runbook.md), [recovery-results.md](reports/recovery-results.md) | **Completed** |
| `15` | Learning assessment | [lessons-learned.md](docs/lessons-learned.md), [known-limitations.md](docs/known-limitations.md), [phase-assessment.md](reports/phase-assessment.md) | **Completed** |
