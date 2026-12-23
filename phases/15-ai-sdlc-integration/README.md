# Phase 15: AI SDLC Platform Integration (`Gate F`)

> **Scope:** Platform-Side AI SDLC Delivery & Closed-Loop Orchestration (Mock / Local Platform Validation)  
> **Guiding principle:** Receive synthetic candidates -> build & store immutable S3 manifests -> evaluate against explicit thresholds -> allow or block promotion -> recover on failure, without live AI SDLC app or Ollama dependencies.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

- **Branch:** `phase/15-ai-sdlc-integration` · **Port:** `8015` · [LOCAL_TESTING.md](LOCAL_TESTING.md)
- **LocalStack Services:** `codebuild,s3,iam,logs` (`USE_LOCALSTACK=true` when Docker/Colima is running; deterministic mock adapter by default)
- **Deferred Externally:** Live AI SDLC runtime & live Ollama evaluation will plug directly into [contracts.py](src/application/contracts.py). Results here reflect **mock / local platform validation**, not live model provider or AWS production deployment.

## Closed-Loop AI SDLC Architecture

![Closed-Loop AI SDLC Operating Architecture](docs/diagrams/ai-sdlc-flow.svg)

*Source: [ai-sdlc-flow.html](docs/diagrams/ai-sdlc-flow.html) · [Architecture](docs/architecture.md)*

## Validation Summary (Mock / Local Platform Validation)

- **Gate F Suite (`./phases/15-ai-sdlc-integration/scripts/validate.sh`):** **`29 passed`** (`7.37s`), **`94%` coverage** (`1219` statements, `77` missed) across all 9 test categories
- **Boundary & Gates A–D Regression (`make test-boundary`):** **`16 passed`** (`2.82s`)
- **Smoke Test (`./phases/15-ai-sdlc-integration/scripts/smoke-test.sh`):** Passed (`AI SDLC + candidate promote/rollback verified`)
- **DevSecOps Scan:** `ruff` PASS, `gitleaks` `0` leaks, `trivy fs` & `trivy config` `0` CRITICAL/HIGH/MEDIUM, `checkov` `passed=38 failed=0`

## Phase 15 Delivery Steps (Steps 01–09 Platform Flow & Steps 01–15 Repo Lifecycle)

| Step | Activity | Primary Deliverable | Status |
| :--- | :--- | :--- | :--- |
| `01` | Scope, interfaces & contracts | [problem-statement.md](docs/problem-statement.md), [architecture.md](docs/architecture.md), [contracts.py](src/application/contracts.py) | **Completed** |
| `02` | Run & promotion state machine | [state.py](src/application/state.py), [test_state.py](tests/unit/test_state.py), [design-decisions.md](docs/design-decisions.md) | **Completed** |
| `03` | Candidate pipeline & ordering | [pipeline.py](src/application/pipeline.py), [ordering.py](src/application/ordering.py), [test_pipeline.py](tests/unit/test_pipeline.py) | **Completed** |
| `04` | Immutable S3 artifact manifests | [artifacts.py](src/application/artifacts.py), [candidate.json](fixtures/synthetic/candidate.json), [test_candidate_lifecycle.py](tests/integration/test_candidate_lifecycle.py) | **Completed** |
| `05` | Evaluation gate & thresholds | [evaluation.py](src/application/evaluation.py), `fixtures/{valid,invalid}/eval-cases.json`, [test_candidate_eval_and_duplicates.py](tests/negative/test_candidate_eval_and_duplicates.py) | **Completed** |
| `06` | Promotion & rollback recovery | [promotion.py](src/application/promotion.py), [rollback.py](src/application/rollback.py), [failover-strategy.md](docs/failover-strategy.md), [recovery-runbook.md](docs/recovery-runbook.md) | **Completed** |
| `07` | LocalStack services (`codebuild,s3,iam,logs`) | [localstack_clients.py](src/handlers/localstack_clients.py), `infrastructure/`, `scripts/` | **Completed** |
| `08` | Failure, security & operational logs | `tests/{edge_cases,failure_injection,security,failover}/`, [edge-cases.md](docs/edge-cases.md), [cost-analysis.md](docs/cost-analysis.md), [lessons-learned.md](docs/lessons-learned.md) | **Completed** |
| `09` | Validation evidence & docs | [test-results.md](reports/test-results.md), [failure-analysis.md](reports/failure-analysis.md), [phase-assessment.md](reports/phase-assessment.md), [LOCAL_TESTING.md](LOCAL_TESTING.md) | **Completed** |
