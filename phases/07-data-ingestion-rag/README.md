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
