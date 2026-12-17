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
