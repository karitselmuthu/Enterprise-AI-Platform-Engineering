# Phase 07 — Data Ingestion, Enterprise Knowledge and RAG

**Branch:** `phase/07-data-ingestion-rag` · **Service Port:** `8007` · **Local Testing:** [LOCAL_TESTING.md](LOCAL_TESTING.md)

## Overview

Phase 07 implements a standalone **Data Ingestion & Grounded RAG Retrieval** service (`07-data-ingestion-rag`) supporting validation, SHA-256 deduplication, raw S3 document durability, overlapping chunking, deterministic embeddings, atomic stale-version eviction, tenant + classification ACL filtering, citation generation, and explicit `no_answer` abstention.

### Step 06 Finding — LocalStack Service Scope

The scaffold README lists `s3, opensearch, bedrock, logs` for LocalStack. On an **8 GB RAM Mac** running **LocalStack Community (`3.8`)**:
- **`s3` and `logs` (plus `iam`)** run reliably locally.
- **`bedrock`** is not included in LocalStack Community, and running **JVM OpenSearch** locally exceeds our container memory budget (`<= 256m` per phase app; OpenSearch Serverless vector engine is absent in OSS).
- Local tests therefore pair deterministic Python adapters (`DeterministicEmbedder` + `InMemoryVectorIndex` + `S3DocumentAdapter`) with LocalStack `s3,logs,iam`, while Terraform gates `aws_opensearch_domain` (`enable_aws_opensearch=false`) and AWS KMS-encrypted S3 + Bedrock IAM policies for AWS Sandbox validation.

## Architecture Diagrams (`diagram-design`)

![RAG Pipeline Flow](docs/diagrams/rag-pipeline-flow.svg)

![RAG Architecture & LocalStack Validation Mapping](docs/diagrams/rag-architecture-selection.svg)

## Quick Validation

```bash
./phases/07-data-ingestion-rag/scripts/smoke-test.sh
./phases/07-data-ingestion-rag/scripts/validate.sh
./scripts/devsecops-scan.sh --phase 07-data-ingestion-rag
```

## Key Deliverables
- [LOCAL_TESTING.md](LOCAL_TESTING.md) — Safe Swagger order, parameter constraints, curl, Docker & LocalStack instructions
- [ADR-001 Document Parser](docs/adr/ADR-001-document-parser.md) & [ADR-002 Vector Store](docs/adr/ADR-002-vector-store.md)
- [Test Results](reports/test-results.md) & [Phase Assessment](reports/phase-assessment.md)

## Phase 07 Progress Tracker (Steps 01–15)

| Step | Activity | Primary Deliverable | Status |
| :--- | :--- | :--- | :--- |
| `01` | Business problem | [business-problem.md](docs/business-problem.md), [scope.md](docs/scope.md) | **Completed** |
| `02` | Learning objectives | [learning-objectives.md](docs/learning-objectives.md), [core-concepts.md](docs/core-concepts.md) | **Completed** |
| `03` | Functional requirements | [functional-requirements.md](docs/functional-requirements.md), [document-contract.md](docs/document-contract.md), [query-contract.md](docs/query-contract.md) | **Completed** |
| `04` | Non-functional requirements | [non-functional-requirements.md](docs/non-functional-requirements.md), [rag-targets.yaml](config/rag-targets.yaml) | **Completed** |
| `05` | Architecture & data flow | [architecture.md](docs/architecture.md), [ingestion-flow.md](docs/ingestion-flow.md), [retrieval-flow.md](docs/retrieval-flow.md), `docs/diagrams/*.svg` | **Completed** |
| `06` | Technology selection | [technology-selection.md](docs/technology-selection.md), [ADR-001](docs/adr/ADR-001-document-parser.md), [ADR-002](docs/adr/ADR-002-vector-store.md) | **Completed** |
| `07` | Folder structure | [folder-structure.md](docs/folder-structure.md) | **Completed** |
| `08` | File-by-file design | [code-design.md](docs/code-design.md), [metadata-schema.md](docs/metadata-schema.md), [development-sequence.md](docs/development-sequence.md) | **Completed** |
| `09` | Application development | `src/application/{ingestion_service.py,retrieval_service.py}`, `src/handlers/`, `Dockerfile`, `docker-compose.yaml`, `infrastructure/` | **Completed** |
| `10` | Application execution | [execution-guide.md](docs/execution-guide.md), [execution-results.md](reports/execution-results.md) | **Completed** |
| `11` | Test data & scenarios | `fixtures/`, [test-scenarios.md](docs/test-scenarios.md), [requirements-traceability.csv](reports/requirements-traceability.csv) | **Completed** |
| `12` | Automated testing | `tests/`, [test-results.md](reports/test-results.md), `junit.xml`, `coverage.xml` (`15` passed, `95%` cov) | **Completed** |
| `13` | Edge cases & failure injection | `tests/failure_injection/`, `tests/edge_cases/`, [failure-scenarios.md](docs/failure-scenarios.md), [failure-analysis.md](reports/failure-analysis.md) | **Completed** |
| `14` | Recovery & validation | `tests/recovery/`, `tests/failover/`, [recovery-runbook.md](docs/recovery-runbook.md), [recovery-results.md](reports/recovery-results.md) | **Completed** |
| `15` | Learning assessment | [lessons-learned.md](docs/lessons-learned.md), [known-limitations.md](docs/known-limitations.md), [phase-assessment.md](reports/phase-assessment.md) | **Completed** |
