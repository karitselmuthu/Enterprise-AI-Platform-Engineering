# Phase 13: FinOps and Cost Optimization

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Measure, attribute, control and optimize infrastructure and AI consumption costs.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

- **Branch:** `phase/13-finops` · **Port:** `8013` · [LOCAL_TESTING.md](LOCAL_TESTING.md)
- **LocalStack Services:** `ce,budgets,cloudwatch,logs`

![FinOps Cost Flow](docs/diagrams/cost-flow.svg)

*Source: [cost-flow.html](docs/diagrams/cost-flow.html)*

![FinOps Architecture & AWS Billing Mapping](docs/diagrams/finops-architecture-selection.svg)

*Source: [finops-architecture-selection.html](docs/diagrams/finops-architecture-selection.html)*

## Validation Summary

- **Phase 13 Suite:** `11 passed` (`0.26s`), `96%` coverage (`./phases/13-finops/scripts/validate.sh`)
- **Boundary B-12 (`08–11 + 13`) & Gate D (`01–13`):** Passed (`tests/boundary/test_08_to_11_13_finops.py`, `tests/boundary/test_gate_d_01_to_13.py`)
- **DevSecOps Scan:** `ruff` PASS, `gitleaks` 0 leaks, `trivy fs` & `trivy config` 0 CRITICAL/HIGH/MEDIUM, `checkov` `passed=17 failed=0`
