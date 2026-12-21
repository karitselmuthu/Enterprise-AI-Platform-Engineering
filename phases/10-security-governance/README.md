# Phase 10: Security, AI Governance and Runtime Guardrails

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Enforce permissions, data protection, input/output safety and policy compliance.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/10-security-governance`
- **Service Port:** `8010` (`LOCAL_TESTING.md` documents Swagger UI and `curl`/local/container workflows)
- **LocalStack Services:** `iam,kms,secretsmanager,logs` (all four supported in LocalStack Community 3.8)
- **Run unit tests:** `make test-unit PHASE=10-security-governance`
- **Validate phase:** `./phases/10-security-governance/scripts/validate.sh` (`make phase-validate PHASE=10-security-governance`)
- **Boundary integration:** `uv run pytest tests/boundary -v` (`B-09` + `Gate C`)
- **Security scans:** `./scripts/devsecops-scan.sh --phase 10-security-governance`
- **Cleanup:** `./phases/10-security-governance/scripts/destroy.sh` (`make phase-destroy PHASE=10-security-governance`)

## Architecture Diagrams

![Security Enforcement and Guardrails Flow](docs/diagrams/security-flow.svg)

*Source: [security-flow.html](docs/diagrams/security-flow.html)*

![Security Architecture & LocalStack Selection](docs/diagrams/security-architecture-selection.svg)

*Source: [security-architecture-selection.html](docs/diagrams/security-architecture-selection.html)*

## Implemented Modules

- `src/config/settings.py`: `SecuritySettings`, `load_security_settings`, YAML RBAC & guardrail policy loader with `SEC_*` overrides
- `src/application/models.py`: Pydantic request/response schemas with Swagger `json_schema_extra` examples
- `src/handlers/guardrails.py`: Prompt length & injection detection (`inspect_input`) + PII/credential redaction (`sanitize_output`)
- `src/handlers/secrets_adapter.py`: `SecretsAndKmsAdapter` supporting `memory` and `localstack` modes with prefix & outage isolation
- `src/application/policy_service.py`: Identity, RBAC tool/classification/secret evaluator, fail-closed outages, and sanitized audit log
- `src/application/router.py` & `src/application/main.py`: FastAPI application (:8010) and dependency container

## Validation Summary

- **Phase 10 suite:** `15 passed` across all 9 test categories, `91%` statement coverage (`./phases/10-security-governance/scripts/validate.sh`)
- **Boundary & Gate C:** `12 passed` (`tests/boundary/test_09_agent_10_security.py` + `tests/boundary/test_gate_c_07_to_10.py`)
- **DevSecOps Scan:** `ruff` PASS, `gitleaks` 0 leaks, `trivy fs` CRITICAL/HIGH/MEDIUM=0, `trivy config` CRITICAL/HIGH/MEDIUM=0, `checkov` 29/29 passed

## Phase 10 Progress Tracker (Steps 01–15)

| Step | Activity | Primary Deliverable | Status |
| :--- | :--- | :--- | :--- |
| `01` | Business problem | [01-business-problem.md](docs/01-business-problem.md), [02-scope.md](docs/02-scope.md) | **Completed** |
| `02` | Learning objectives | [03-learning-objectives.md](docs/03-learning-objectives.md) | **Completed** |
| `03` | Functional requirements | [04-functional-requirements.md](docs/04-functional-requirements.md), [policy-decision.json](contracts/policy-decision.json) | **Completed** |
| `04` | Non-functional requirements | [05-non-functional-requirements.md](docs/05-non-functional-requirements.md), [security-targets.yaml](config/security-targets.yaml) | **Completed** |
| `05` | Architecture | [06-architecture.md](docs/06-architecture.md), `docs/diagrams/*.svg` | **Completed** |
| `06` | Technology selection | [07-technology-selection.md](docs/07-technology-selection.md), [ADR-001](docs/adr/ADR-001-policy-and-guardrails.md), [ADR-002](docs/adr/ADR-002-secrets-kms-localstack.md) | **Completed** |
| `07` | Folder structure | [08-folder-structure.md](docs/08-folder-structure.md) | **Completed** |
| `08` | Code design | [09-code-design.md](docs/09-code-design.md), [10-policy-contract.md](docs/10-policy-contract.md) | **Completed** |
| `09` | Development | `src/application/policy_service.py`, `src/handlers/{guardrails.py,secrets_adapter.py}`, [policies.yaml](src/config/policies.yaml) | **Completed** |
| `10` | Execution | `scripts/deploy.sh`, [11-execution-guide.md](docs/11-execution-guide.md), [execution-results.md](reports/execution-results.md) | **Completed** |
| `11` | Test data | `fixtures/{identities,policies,prompts,valid,invalid,synthetic}/`, [12-test-scenarios.md](docs/12-test-scenarios.md) | **Completed** |
| `12` | Automated testing | `tests/{unit,integration,security}/`, [test-results.md](reports/test-results.md), `junit.xml`, `coverage.xml` (`15` passed, `91%` cov) | **Completed** |
| `13` | Failure injection | `tests/{failure_injection,edge_cases}/`, [edge-cases.md](docs/edge-cases.md), [failure-analysis.md](reports/failure-analysis.md) | **Completed** |
| `14` | Recovery | `tests/{recovery,failover}/`, [13-recovery-runbook.md](docs/13-recovery-runbook.md), [recovery-results.md](reports/recovery-results.md) | **Completed** |
| `15` | Assessment | [14-lessons-learned.md](docs/14-lessons-learned.md), [15-security-assessment.md](docs/15-security-assessment.md), [phase-assessment.md](reports/phase-assessment.md) | **Completed** |
