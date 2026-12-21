# Phase 12: Reliability, Failover and Disaster Recovery

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Build recovery mechanisms and demonstrate resilience against controlled failures.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

- **Branch:** `phase/12-reliability-disaster-recovery` · **Port:** `8012` · [LOCAL_TESTING.md](LOCAL_TESTING.md)
- **LocalStack Services:** `s3,dynamodb,route53,logs`

![Recovery Flow](docs/diagrams/recovery-flow.svg)

*Source: [recovery-flow.html](docs/diagrams/recovery-flow.html)*

![Reliability Architecture & LocalStack Mapping](docs/diagrams/reliability-architecture-selection.svg)

*Source: [reliability-architecture-selection.html](docs/diagrams/reliability-architecture-selection.html)*

## Validation Summary

- **Phase 12 Suite:** `11 passed` (`0.25s`), `96%` coverage (`./phases/12-reliability-disaster-recovery/scripts/validate.sh`)
- **Boundary B-11 (`01–11 + 12`):** Passed (`tests/boundary/test_11_reliability_dr.py`)
- **DevSecOps Scan:** `ruff` PASS, `gitleaks` 0 leaks, `trivy fs` & `trivy config` 0 CRITICAL/HIGH/MEDIUM, `checkov` `passed=23 failed=0`
