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
