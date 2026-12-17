# Folder Structure — Phase 07

- `config/rag-targets.yaml`: Runtime defaults and latency/size bounds (`port: 8007`, `max_file_bytes: 262144`).
- `src/config/settings.py`: `RagSettings` (`PhaseSettings`) and `RagConfigError` validator.
- `src/application/`: `models.py`, `ingestion_service.py`, `retrieval_service.py`, `router.py`, `main.py`.
- `src/handlers/`: `parser.py` (validation & parsing), `chunker.py` (overlapping window), `embedder.py` (normalized vector + outage simulation), `vector_store.py` (cosine index + S3 raw store).
- `infrastructure/`: `terraform/` (`s3`, `logs`, `iam`, gated `opensearch`) and `localstack/compose.yaml` (`s3,logs,iam`).
- `fixtures/`: `documents/` (`valid`, `invalid`, `versions`) and `queries/` (`queries.json`).
- `tests/`: 9 test categories (`unit`, `integration`, `negative`, `edge_cases`, `failure_injection`, `failover`, `recovery`, `performance`, `security`).
