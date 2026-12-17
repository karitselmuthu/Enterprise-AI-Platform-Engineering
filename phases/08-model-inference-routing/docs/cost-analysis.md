# Cost Analysis — Phase 08

## Local Footprint (8 GB RAM Mac)
- **FastAPI container (`256m`, `0.5` vCPU):** Zero live Bedrock API charges locally (`MockModelProvider`).
- **LocalStack (`ssm,logs,iam`):** Capped at `1024m` when invoked.

## Modeled AWS Bedrock Cost Attribution
- `fast-lite` (`Nova Micro` tier): `$0.0001 / 1K` in, `$0.0004 / 1K` out — **30x+ cheaper** than `reasoning-pro` for classification/extraction tasks.
- `balanced-std` (`Claude Haiku` tier): `$0.001 / 1K` in, `$0.005 / 1K` out — default for RAG synthesis (`rag-qa`).
- `reasoning-pro` (`Claude Sonnet` tier): `$0.003 / 1K` in, `$0.015 / 1K` out — reserved for complex analysis.
- **Abstention Savings:** Short-circuiting `rag_answered=false` avoids paying completion tokens on unanswerable queries.
