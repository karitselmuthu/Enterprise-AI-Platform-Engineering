# Phase 01: API Gateway and Ingress

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Manage authentication, request validation, throttling and API access independently of model routing.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/01-api-gateway-ingress`
- **LocalStack Services:** `apigateway,lambda,iam,logs`
- **Run unit tests:** `make test-unit PHASE=01-api-gateway-ingress`
- **Validate phase:** `make phase-validate PHASE=01-api-gateway-ingress`
- **Cleanup:** `make phase-destroy PHASE=01-api-gateway-ingress`

## Phase 01 Progress Tracker (15-Step Methodology)

| Step | Activity | Primary Deliverable | Status |
| :--- | :--- | :--- | :--- |
| `01` | Business problem | [01-business-problem.md](docs/01-business-problem.md), [02-use-cases.md](docs/02-use-cases.md), [03-scope.md](docs/03-scope.md) | **Completed** |
| `02` | Learning objectives | Learning documentation (`docs/04..06`) | Pending |
| `03` | Functional requirements | Requirements & API contracts (`docs/07`, `contracts/`) | Pending |
| `04` | Non-functional requirements | NFRs & acceptance criteria (`docs/08..09`, `config/`) | Pending |
| `05` | Architecture | Architecture docs & `diagram-design` SVGs (`docs/10..12`, `docs/diagrams/`) | Pending |
| `06` | Technology selection | Stack & ADRs (`docs/13..14`, `docs/adr/`) | Pending |
| `07` | Folder structure | Application scaffold review | Existing scaffold — review required |
| `08` | Code discussion | Module design (`docs/15..17`) | Pending |
| `09` | Application development | Working application (`src/`, IaC, scripts) | Pending |
| `10` | Application execution | Execution guide & evidence (`docs/18`, `reports/execution-results.md`) | Pending |
| `11` | Test data preparation | Synthetic datasets (`fixtures/`, `docs/19`) | Pending |
| `12` | Automated testing | Test suites & reports (`tests/`, `reports/test-results.md`) | Pending |
| `13` | Failure injection | Fault injection & failure analysis (`docs/20..21`, `reports/failure-analysis.md`) | Pending |
| `14` | Recovery validation | Recovery & failover evidence (`docs/22..23`, `reports/`) | Pending |
| `15` | Learning assessment | Final phase assessment (`docs/24..28`, `reports/phase-assessment.md`) | Pending |

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, lessons-learned, and 15-step learning docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`
