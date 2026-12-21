# Phase 01: API Gateway and Ingress

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Manage authentication, request validation, throttling and API access independently of model routing.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/01-api-gateway-ingress`
- **LocalStack Services:** `apigateway,lambda,iam,logs`
- **Run local server:** `./phases/01-api-gateway-ingress/scripts/run-local.sh`
- **Run smoke test:** `./phases/01-api-gateway-ingress/scripts/smoke-test.sh`
- **Validate phase (`ruff` + `pytest` + coverage):** `make phase-validate PHASE=01-api-gateway-ingress`
- **Cleanup:** `make phase-destroy PHASE=01-api-gateway-ingress`

## Architecture Diagrams

![Gateway Request Processing Flow](docs/diagrams/request-flow.svg)

*Source: [request-flow.html](docs/diagrams/request-flow.html) · [Local](docs/diagrams/local-architecture.svg) · [AWS](docs/diagrams/aws-architecture.svg)*

## Phase 01 Progress Tracker (Steps 01–15)

| Step | Activity | Primary Deliverable | Status |
| :--- | :--- | :--- | :--- |
| `01` | Business problem | [01-business-problem.md](docs/01-business-problem.md), [02-use-cases.md](docs/02-use-cases.md), [03-scope.md](docs/03-scope.md) | **Completed** |
| `02` | Learning objectives | [04-learning-objectives.md](docs/04-learning-objectives.md), [05-core-concepts.md](docs/05-core-concepts.md), [06-aws-service-mapping.md](docs/06-aws-service-mapping.md) | **Completed** |
| `03` | Functional requirements | [07-functional-requirements.md](docs/07-functional-requirements.md), [openapi.yaml](contracts/openapi.yaml), schemas | **Completed** |
| `04` | Non-functional requirements | [08-non-functional-requirements.md](docs/08-non-functional-requirements.md), [09-acceptance-criteria.md](docs/09-acceptance-criteria.md), [performance-targets.yaml](config/performance-targets.yaml) | **Completed** |
| `05` | Architecture | [10-architecture.md](docs/10-architecture.md), [11-request-lifecycle.md](docs/11-request-lifecycle.md), [12-failure-points.md](docs/12-failure-points.md), SVGs in `docs/diagrams/` | **Completed** |
| `06` | Technology selection | [13-technology-stack.md](docs/13-technology-stack.md), [14-alternatives.md](docs/14-alternatives.md), `docs/adr/ADR-001..004` | **Completed** |
| `07` | Folder structure | Reviewed & aligned with monorepo layout | **Completed** |
| `08` | Code discussion | [15-code-design.md](docs/15-code-design.md), [16-module-responsibilities.md](docs/16-module-responsibilities.md), [17-development-sequence.md](docs/17-development-sequence.md) | **Completed** |
| `09` | Application development | `src/`, `config/gateway.yaml`, `Dockerfile`, `docker-compose.yaml`, `infrastructure/`, `scripts/` | **Completed** |
| `10` | Application execution | [18-execution-guide.md](docs/18-execution-guide.md), [execution-results.md](reports/execution-results.md) | **Completed** |
| `11` | Test data preparation | `scripts/generate-test-data.py`, `fixtures/manifest.json` (`1,450` records), [19-test-scenarios.md](docs/19-test-scenarios.md) | **Completed** |
| `12` | Automated testing | `tests/`, [test-results.md](reports/test-results.md), `reports/junit.xml`, `reports/coverage.xml` (`49` passed, `96%` coverage) | **Completed** |
| `13` | Failure injection | `tests/failure_injection/`, [20-edge-cases.md](docs/20-edge-cases.md), [21-failure-injection.md](docs/21-failure-injection.md), [failure-analysis.md](reports/failure-analysis.md) | **Completed** |
| `14` | Recovery validation | `tests/recovery/`, `tests/failover/`, [22-recovery-runbook.md](docs/22-recovery-runbook.md), [23-failover-strategy.md](docs/23-failover-strategy.md), [recovery-results.md](reports/recovery-results.md) | **Completed** |
| `15` | Learning assessment | [24-lessons-learned.md](docs/24-lessons-learned.md)–[28-known-limitations.md](docs/28-known-limitations.md), [phase-assessment.md](reports/phase-assessment.md) | **Completed** |
