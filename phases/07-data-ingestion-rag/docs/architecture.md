# Architecture — Phase 07 Data Ingestion, Enterprise Knowledge and RAG

Phase 07 separates **raw source durability** (S3 object store adapter) from **derived vector retrieval** (deterministic embeddings + tenant/classification-filtered vector index) so an index failure or document revision can rebuild cleanly from stored raw documents without losing knowledge state.

![RAG Pipeline Flow](diagrams/rag-pipeline-flow.svg)

![RAG Architecture & LocalStack Validation Mapping](diagrams/rag-architecture-selection.svg)
