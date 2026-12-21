# Phase 11: Observability, AgentOps, Evaluation and LLMOps

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Measure execution, evaluate quality, manage prompt versions and detect regressions.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

- **Branch:** `phase/11-observability-agentops` · **Port:** `8011` · [LOCAL_TESTING.md](LOCAL_TESTING.md)
- **LocalStack Services:** `logs,cloudwatch,xray`
- **Alert & Prompt Docs:** [alert-coverage-matrix.md](docs/alert-coverage-matrix.md) · [ADR-002-prompt-model-lifecycle-boundary.md](docs/adr/ADR-002-prompt-model-lifecycle-boundary.md)

![Observability Flow](docs/diagrams/observability-flow.svg)

*Source: [observability-flow.html](docs/diagrams/observability-flow.html)*

![Observability Architecture & LocalStack Mapping](docs/diagrams/observability-architecture-selection.svg)

*Source: [observability-architecture-selection.html](docs/diagrams/observability-architecture-selection.html)*

## Validation Summary

- **Phase 11 Suite:** `12 passed` (`0.28s`), `95%` coverage (`./phases/11-observability-agentops/scripts/validate.sh`)
- **Boundary B-10 (`10 + 11`):** Passed (`tests/boundary/test_10_security_11_observability.py`)
- **DevSecOps Scan:** `ruff` PASS, `gitleaks` 0 leaks, `trivy fs` & `trivy config` 0 CRITICAL/HIGH/MEDIUM, `checkov` `passed=17 failed=0`
