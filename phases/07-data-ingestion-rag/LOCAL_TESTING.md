# Local Testing Guide — Phase 07 (Data Ingestion, Enterprise Knowledge & RAG)

Standalone instructions and **input parameter reference** for testing Phase 07 on an **8 GB RAM Mac**.

> **Safe Swagger UI execution order (`http://127.0.0.1:8007/docs`):**
> 1. Run `GET /health` and `GET /ready`.
> 2. Ingest a document via `POST /documents/ingest` (`doc_id: "sla-policy-2026"`). Repeat once to verify `deduplicated: true`.
> 3. Query via `POST /rag/retrieve` -> observe `answered: true`, `citations`, and formatted `context_text`.
> 4. Query an unrelated topic -> verify `answered: false` (`no_answer_reason: "NO_RELEVANT_CHUNKS"`).
> 5. Update the document (`content` modified, same `doc_id`) -> verify `doc_version: 2` and `stale_chunks_removed >= 1`.
> 6. If testing dependency outages with `POST /rag/toggle`, set both flags back to `true` afterward and call `POST /documents/reindex` if needed.

---

## 1. Input Parameters & Sample Payloads

### `POST /documents/ingest` (`IngestDocumentRequest`)

| Field | Type | Required | Allowed Values / Bounds | Sample Value |
| :--- | :--- | :---: | :--- | :--- |
| `tenant_id` | `string` | **Yes** | `^[a-zA-Z0-9_-]+$` (`1–64`) | `"acme-fin"` |
| `doc_id` | `string` | **Yes** | `^[a-zA-Z0-9_.-]+$` (`1–64`) | `"sla-policy-2026"` |
| `title` | `string` | **Yes** | `1–200` chars | `"Enterprise SLA Tier Gold Policy"` |
| `content_type` | `string` | No | `text/plain`, `text/markdown`, `application/json` | `"text/markdown"` |
| `content` | `string` | **Yes** | Non-empty UTF-8 up to `262144` bytes | `"# Gold SLA Policy\n..."` |
| `classification` | `enum` | No (`"internal"`) | `public`, `internal`, `restricted` | `"internal"` |
| `simulate_corrupt` | `bool` | No (`false`) | `true` -> `422 CORRUPT_DOCUMENT` | `false` |

### `POST /rag/retrieve` (`RetrieveQueryRequest`)

| Field | Type | Required | Allowed Values / Bounds | Sample Value |
| :--- | :--- | :---: | :--- | :--- |
| `tenant_id` | `string` | **Yes** | `^[a-zA-Z0-9_-]+$` | `"acme-fin"` |
| `query` | `string` | **Yes** | `2–512` chars | `"Gold SLA latency and audit log retention?"` |
| `top_k` | `int` | No (`3`) | `1..20` | `3` |
| `min_similarity` | `float \| null` | No (`0.15`) | `0.0..1.0` | `0.15` |
| `allowed_classifications` | `list` | No | Subset of `public`, `internal`, `restricted` | `["public", "internal"]` |

### Environment Overrides

| Variable | Default | Purpose | Fault Test Example |
| :--- | :---: | :--- | :--- |
| `RAG_PORT` | `8007` | FastAPI port | `99999` -> `RagConfigError` |
| `RAG_VECTOR_BACKEND` | `memory` | Vector store backend (`memory` \| `opensearch`) | `faiss` -> `RagConfigError` |
| `RAG_OPENSEARCH_ENDPOINT` | `""` | OpenSearch HTTPS endpoint for SigV4 `_bulk`/`_search` | Unset with `opensearch` -> `503 INDEX_UNAVAILABLE` |
| `RAG_OPENSEARCH_INDEX` | `eaipe-phase07-chunks` | Target OpenSearch index name | `""` -> `RagConfigError` |
| `RAG_EMBEDDING_BACKEND` | `hash` | Embedding backend (`hash` \| `bedrock`) | `bedrock` w/o Titan ID -> `RagConfigError` |
| `RAG_EMBEDDING_MODEL_ID` | `deterministic-hash-64` | Selects model dimension (`amazon.titan-embed-text-v2:0` = `1024`) | Conflicting `RAG_EMBEDDING_DIM` -> `RagConfigError` |
| `RAG_OPENSEARCH_VERSION` | `2.13` | Derives k-NN engine (`lucene` + `cosinesimil` pre-filter for `2.9+`; `faiss` for `serverless`) | `< 2.9` / mismatch -> `503 INDEX_UNAVAILABLE` |
| `RAG_ENABLE_S3_MIRROR` | `false` | Auto-create `boto3` S3 client for raw doc mirroring | `true` without S3 -> client error |
| `RAG_MAX_FILE_BYTES` | `262144` | Max upload size | `32` -> tests `413 PAYLOAD_TOO_LARGE` |
| `RAG_CHUNK_SIZE_CHARS` | `320` | Chunk window width | `120` |
| `RAG_CHUNK_OVERLAP_CHARS` | `64` | Overlap window width | `400` -> `RagConfigError` (`>= chunk_size`) |

---

## 2. Local Execution, Boundary & DevSecOps Commands

```bash
./phases/07-data-ingestion-rag/scripts/smoke-test.sh
./phases/07-data-ingestion-rag/scripts/run-local.sh
./phases/07-data-ingestion-rag/scripts/validate.sh
./scripts/devsecops-scan.sh --phase 07-data-ingestion-rag
```

## 3. Docker / Colima & LocalStack (`s3,logs,iam`)

```bash
make colima-start
./phases/07-data-ingestion-rag/scripts/run-docker.sh
curl -s http://localhost:8007/ready | python3 -m json.tool
PLATFORM_ENV=docker ./phases/07-data-ingestion-rag/scripts/destroy.sh
make colima-stop
```

## 4. OpenSearch SigV4 Vector Backend & S3 Mirroring

```bash
RAG_VECTOR_BACKEND=opensearch \
  RAG_OPENSEARCH_ENDPOINT=https://search-eaipe-sandbox.us-east-1.es.amazonaws.com \
  RAG_OPENSEARCH_INDEX=eaipe-phase07-chunks \
  RAG_ENABLE_S3_MIRROR=true \
  ./phases/07-data-ingestion-rag/scripts/run-local.sh
```
