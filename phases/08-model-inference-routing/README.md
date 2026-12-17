# Phase 08 — Model Inference and Intelligent Routing

**Branch:** `phase/08-model-inference-routing` · **Service Port:** `8008` · **Local Testing:** [LOCAL_TESTING.md](LOCAL_TESTING.md)

## Overview

Phase 08 implements a provider-neutral **Model Inference & Intelligent Routing** service (`08-model-inference-routing`) supporting task-class routing (`classification`, `summarization`, `rag-qa`, `reasoning`), version pinning, approved fallback chains on `429`/`502`/`503`/`504`, tenant USD budget enforcement, normalized token/cost accounting, and grounded RAG abstention (`B-07`).

### Step 06 Finding — LocalStack vs. Mock Provider

The Phase 08 README lists `bedrock, ssm, logs` for LocalStack:
- **`ssm` and `logs` (plus `iam`)** run in LocalStack Community (`3.8`) and store dynamic routing parameter overrides plus telemetry logs.
- **`bedrock` (`bedrock-runtime`)** is not supported in LocalStack OSS. Local/CI execution therefore runs `MockModelProvider` (`fast-lite`, `balanced-std`, `reasoning-pro`) with full fault injection (`unavailable`, `throttled`, `timeout`, `malformed`), while `BedrockProviderAdapter` encapsulates `boto3("bedrock-runtime")` cleanly for AWS Sandbox testing.

## Architecture Diagrams (`diagram-design`)

![Inference Routing Flow](docs/diagrams/inference-routing-flow.svg)

![Inference Architecture & LocalStack Mapping](docs/diagrams/inference-architecture-selection.svg)

## Quick Validation

```bash
./phases/08-model-inference-routing/scripts/smoke-test.sh
./phases/08-model-inference-routing/scripts/validate.sh
uv run pytest tests/boundary -v
./scripts/devsecops-scan.sh --phase 08-model-inference-routing
```

## Key Deliverables
- [LOCAL_TESTING.md](LOCAL_TESTING.md) — Swagger order, parameter constraints, curl, and Docker/LocalStack usage
- [ADR-001 Model Provider](docs/adr/ADR-001-model-provider.md) & [ADR-002 Routing Policy](docs/adr/ADR-002-routing-policy.md)
- [Test Results](reports/test-results.md) & [Phase Assessment](reports/phase-assessment.md)
