# Phase 06 — Caching and Performance Optimization

**Branch:** `phase/06-caching-performance` · **Service Port:** `8006` · **Local Testing:** [LOCAL_TESTING.md](LOCAL_TESTING.md)

## Overview

Phase 06 implements an enterprise **Cache-Aside + Bounded LRU + TTL + Single-Flight** layer (`06-caching-performance`) wrapping a deterministic `15 ms` origin workload so cached vs. uncached latency, hit rate, write invalidation, stampede suppression, and cache-outage fallback can be benchmarked independently.

### Step 06 Finding — LocalStack Service Scope

The repository scaffold specifies `dynamodb,ssm,logs` for Phase 06 LocalStack. LocalStack Community (`3.8`) **does not include Amazon ElastiCache**, and neither DynamoDB nor SSM Parameter Store should be misrepresented as an application cache. Therefore:
- **Local Python / Docker (`CACHE_BACKEND=memory-lru`):** Bounded thread-safe `OrderedDict` LRU + monotonic TTL + per-key single-flight lock (`src/application/cache_service.py`) wrapping `DeterministicWorkload`.
- **LocalStack (`dynamodb,ssm,logs,iam`):** Origin persistence table (`dynamodb`), dynamic TTL parameter (`/eaipe-phase06/local/cache/default-ttl-seconds` via `ssm`), and log group (`logs`).
- **AWS Sandbox (`enable_aws_elasticache=true`):** Amazon ElastiCache Serverless (`Valkey 7`).

## Architecture Diagrams (`diagram-design`)

![Cache Lifecycle Flow](docs/diagrams/cache-lifecycle-flow.svg)

![Cache Architecture & Validation Mapping](docs/diagrams/cache-architecture-selection.svg)

## Quick Validation

```bash
./phases/06-caching-performance/scripts/smoke-test.sh
./phases/06-caching-performance/scripts/benchmark.sh
./phases/06-caching-performance/scripts/validate.sh
uv run pytest tests/boundary -v
./scripts/devsecops-scan.sh --phase 06-caching-performance
```

## Key Deliverables
- [LOCAL_TESTING.md](LOCAL_TESTING.md) — Swagger UI order, parameter bounds, curl, Docker, LocalStack instructions
- [ADR-001 Cache Choice](docs/adr/ADR-001-cache-choice.md) — Rationale for memory-LRU locally & ElastiCache Serverless on AWS
- [Performance Results](reports/performance-results.md) & [Phase Assessment](reports/phase-assessment.md)

## Phase 06 Progress Tracker (Steps 01–15)

| Step | Activity | Primary Deliverable | Status |
| :--- | :--- | :--- | :--- |
| `01` | Business problem | [business-problem.md](docs/business-problem.md), [scope.md](docs/scope.md) | **Completed** |
| `02` | Learning objectives | [learning-objectives.md](docs/learning-objectives.md), [core-concepts.md](docs/core-concepts.md) | **Completed** |
| `03` | Functional requirements | [functional-requirements.md](docs/functional-requirements.md), [cache-contract.md](docs/cache-contract.md) | **Completed** |
| `04` | Non-functional requirements | [non-functional-requirements.md](docs/non-functional-requirements.md), [performance-targets.yaml](config/performance-targets.yaml) | **Completed** |
| `05` | Architecture & data flow | [architecture.md](docs/architecture.md), [cache-lifecycle.md](docs/cache-lifecycle.md), `docs/diagrams/*.svg` | **Completed** |
| `06` | Technology selection | [technology-selection.md](docs/technology-selection.md), [ADR-001](docs/adr/ADR-001-cache-choice.md) | **Completed** |
| `07` | Folder structure | [folder-structure.md](docs/folder-structure.md) | **Completed** |
| `08` | File-by-file design | [code-design.md](docs/code-design.md), [cache-key-design.md](docs/cache-key-design.md), [development-sequence.md](docs/development-sequence.md) | **Completed** |
| `09` | Application development | `src/application/{cache_service.py,workload.py}`, `Dockerfile`, `docker-compose.yaml`, `infrastructure/` | **Completed** |
| `10` | Application execution | [execution-guide.md](docs/execution-guide.md), [execution-results.md](reports/execution-results.md), [performance-results.md](reports/performance-results.md) | **Completed** |
| `11` | Test data & scenarios | `fixtures/`, [test-scenarios.md](docs/test-scenarios.md), [requirements-traceability.csv](reports/requirements-traceability.csv) | **Completed** |
| `12` | Automated testing | `tests/`, [test-results.md](reports/test-results.md), `junit.xml`, `coverage.xml` (`18` passed, `96%` cov) | **Completed** |
| `13` | Edge cases & failure injection | `tests/failure_injection/`, `tests/edge_cases/`, [failure-scenarios.md](docs/failure-scenarios.md), [failure-analysis.md](reports/failure-analysis.md) | **Completed** |
| `14` | Recovery & validation | `tests/recovery/`, `tests/failover/`, [recovery-runbook.md](docs/recovery-runbook.md), [recovery-results.md](reports/recovery-results.md) | **Completed** |
| `15` | Learning assessment | [lessons-learned.md](docs/lessons-learned.md), [known-limitations.md](docs/known-limitations.md), [cost-analysis.md](docs/cost-analysis.md), [phase-assessment.md](reports/phase-assessment.md) | **Completed** |
