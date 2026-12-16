# Phase 07: Data Ingestion, Enterprise Knowledge and RAG

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Build reliable ingestion, parsing, chunking, embedding, indexing and grounded retrieval.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/07-data-ingestion-rag`
- **LocalStack Services:** `s3,opensearch,bedrock,logs`
- **Run unit tests:** `make test-unit PHASE=07-data-ingestion-rag`
- **Validate phase:** `make phase-validate PHASE=07-data-ingestion-rag`
- **Cleanup:** `make phase-destroy PHASE=07-data-ingestion-rag`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`
