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

## Phase 11 Progress Tracker (Steps 01–15)

| Step | Activity | Primary Deliverable | Status |
| :--- | :--- | :--- | :--- |
| `01` | Business problem | [01-business-problem.md](docs/01-business-problem.md), [02-scope.md](docs/02-scope.md) | **Completed** |
| `02` | Learning objectives | [03-learning-objectives.md](docs/03-learning-objectives.md) | **Completed** |
| `03` | Functional requirements | [04-functional-requirements.md](docs/04-functional-requirements.md), [trace-event.json](contracts/trace-event.json), [evaluation-result.json](contracts/evaluation-result.json) | **Completed** |
| `04` | Non-functional requirements | [05-non-functional-requirements.md](docs/05-non-functional-requirements.md), [observability-targets.yaml](config/observability-targets.yaml), [alert-coverage-matrix.md](docs/alert-coverage-matrix.md) | **Completed** |
| `05` | Architecture | [06-architecture.md](docs/06-architecture.md), `docs/diagrams/*.svg` | **Completed** |
| `06` | Technology selection | [07-technology-selection.md](docs/07-technology-selection.md), [ADR-001](docs/adr/ADR-001-telemetry-and-eval.md), [ADR-002](docs/adr/ADR-002-prompt-model-lifecycle-boundary.md) | **Completed** |
| `07` | Folder structure | [08-folder-structure.md](docs/08-folder-structure.md) | **Completed** |
| `08` | Code design | [09-code-design.md](docs/09-code-design.md), [10-telemetry-schema.md](docs/10-telemetry-schema.md) | **Completed** |
| `09` | Development | `src/application/{telemetry.py,evaluator.py}`, `src/handlers/redactor.py`, `infrastructure/` | **Completed** |
| `10` | Execution | `scripts/deploy.sh`, [11-execution-guide.md](docs/11-execution-guide.md), [execution-results.md](reports/execution-results.md) | **Completed** |
| `11` | Test data | `fixtures/{traces,evaluations,valid,invalid,synthetic}/`, [12-test-scenarios.md](docs/12-test-scenarios.md) | **Completed** |
| `12` | Automated testing | `tests/{unit,integration,evaluation}/`, [test-results.md](reports/test-results.md), `junit.xml`, `coverage.xml` (`12` passed, `95%` cov) | **Completed** |
| `13` | Failure injection | `tests/{failure_injection,edge_cases}/`, [edge-cases.md](docs/edge-cases.md), [failure-analysis.md](reports/failure-analysis.md) | **Completed** |
| `14` | Recovery | `tests/{recovery,failover}/`, [13-recovery-runbook.md](docs/13-recovery-runbook.md), [recovery-results.md](reports/recovery-results.md) | **Completed** |
| `15` | Assessment | [14-lessons-learned.md](docs/14-lessons-learned.md), [15-known-limitations.md](docs/15-known-limitations.md), [phase-assessment.md](reports/phase-assessment.md) | **Completed** |
