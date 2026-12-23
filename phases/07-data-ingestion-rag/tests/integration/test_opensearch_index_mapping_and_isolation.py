"""Clean-index integration tests for OpenSearch kNN pre-filter, restarts, and isolation."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
from application.main import create_rag_app
from application.models import IngestDocumentRequest
from botocore.credentials import Credentials
from config.settings import RagConfigError, load_rag_settings
from fastapi.testclient import TestClient
from handlers.embedder import BedrockEmbedder
from handlers.vector_store import (
    IndexedChunk,
    IndexUnavailableError,
    OpenSearchVectorIndex,
    cos_sim_to_opensearch_min_score,
)


class _CleanOpenSearchIndexSimulator:
    """Enforces clean-index creation, lucene/faiss pre-filter rules, and _delete_by_query."""

    def __init__(self) -> None:
        self.indices: dict[str, dict[str, Any]] = {}
        self.docs: dict[str, dict[str, dict[str, Any]]] = {}
        self.methods_seen: list[tuple[str, str]] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.methods_seen.append((request.method, request.url.path))
        parts = [p for p in request.url.path.split("/") if p]
        index_name = parts[0]

        if len(parts) == 1 and request.method == "GET":
            if index_name not in self.indices:
                return httpx.Response(404, json={"error": {"type": "index_not_found_exception"}})
            return httpx.Response(200, json={index_name: self.indices[index_name]})

        if len(parts) == 1 and request.method == "PUT":
            body = json.loads(request.content.decode("utf-8"))
            emb_props = body.get("mappings", {}).get("properties", {}).get("embedding", {})
            emb_method = emb_props.get("method", {})
            if (
                emb_method.get("engine") == "faiss"
                and emb_method.get("space_type") == "cosinesimil"
            ):
                return httpx.Response(
                    400, json={"error": "faiss + cosinesimil rejected on OpenSearch <= 2.18"}
                )
            self.indices[index_name] = body
            self.docs.setdefault(index_name, {})
            return httpx.Response(200, json={"acknowledged": True, "index": index_name})

        if request.url.path.endswith("/_mapping") and request.method == "PUT":
            body = json.loads(request.content.decode("utf-8"))
            props = self.indices[index_name]["mappings"]["properties"]
            props.update(body["properties"])
            return httpx.Response(200, json={"acknowledged": True})

        if request.url.path.endswith("/_delete_by_query") and request.method == "POST":
            if index_name not in self.indices:
                return httpx.Response(404, json={"error": "index missing"})
            payload = json.loads(request.content.decode("utf-8"))
            bool_q = payload["query"]["bool"]
            filters = bool_q["filter"]
            tenant_id = next(
                f["term"]["tenant_id"] for f in filters if "tenant_id" in f.get("term", {})
            )
            doc_id = next(f["term"]["doc_id"] for f in filters if "doc_id" in f.get("term", {}))
            excluded_ids: set[str] = set()
            for clause in bool_q.get("must_not", []):
                excluded_ids.update(clause.get("ids", {}).get("values", []))
            to_delete = [
                cid
                for cid, doc in self.docs[index_name].items()
                if doc.get("tenant_id") == tenant_id
                and doc.get("doc_id") == doc_id
                and cid not in excluded_ids
            ]
            for cid in to_delete:
                self.docs[index_name].pop(cid, None)
            return httpx.Response(200, json={"deleted": len(to_delete)})

        if request.url.path.endswith("/_bulk"):
            if index_name not in self.indices:
                return httpx.Response(404, json={"error": "index missing"})
            props = self.indices[index_name]["mappings"]["properties"]
            expected_dim = props["embedding"]["dimension"]
            lines = [line for line in request.content.decode("utf-8").splitlines() if line.strip()]
            i = 0
            while i < len(lines):
                action = json.loads(lines[i])
                if "delete" in action:
                    self.docs[index_name].pop(action["delete"]["_id"], None)
                    i += 1
                elif "index" in action:
                    doc = json.loads(lines[i + 1])
                    if len(doc["embedding"]) != expected_dim:
                        return httpx.Response(400, json={"error": "dimension mismatch"})
                    self.docs[index_name][action["index"]["_id"]] = doc
                    i += 2
                else:
                    i += 1
            return httpx.Response(200, json={"errors": False})

        if request.url.path.endswith("/_search"):
            if index_name not in self.indices:
                return httpx.Response(404, json={"error": "index missing"})
            props = self.indices[index_name]["mappings"]["properties"]
            assert props["tenant_id"]["type"] == "keyword"
            assert props["classification"]["type"] == "keyword"
            assert props["doc_id"]["type"] == "keyword"
            assert props["embedding"]["type"] == "knn_vector"

            engine = props["embedding"]["method"]["engine"]
            if engine not in {"lucene", "faiss"}:
                return httpx.Response(
                    400, json={"error": f"engine '{engine}' does not support knn pre-filtering"}
                )

            payload = json.loads(request.content.decode("utf-8"))
            if payload.get("size") == 0 and "aggs" in payload:
                filters = payload["query"]["bool"]["filter"]
                tenant_id = next(f["term"]["tenant_id"] for f in filters if "term" in f)
                doc_ids = set(next(f["terms"]["doc_id"] for f in filters if "terms" in f))
                max_by_doc: dict[str, int] = {}
                for doc in self.docs[index_name].values():
                    if doc["tenant_id"] == tenant_id and doc["doc_id"] in doc_ids:
                        did = doc["doc_id"]
                        ver = int(doc.get("doc_version", 1))
                        if did not in max_by_doc or ver > max_by_doc[did]:
                            max_by_doc[did] = ver
                buckets = [
                    {"key": did, "max_ver": {"value": max_ver}}
                    for did, max_ver in sorted(max_by_doc.items())
                ]
                return httpx.Response(200, json={"aggregations": {"by_doc": {"buckets": buckets}}})
            min_score = float(payload.get("min_score", 0.0))
            knn_emb = payload.get("query", {}).get("knn", {}).get("embedding")
            if not knn_emb or "filter" not in knn_emb:
                return httpx.Response(
                    400, json={"error": "filter must sit inside knn clause for pre-filtering"}
                )
            filters = knn_emb["filter"]["bool"]["filter"]
            tenant_id = next(f["term"]["tenant_id"] for f in filters if "term" in f)
            allowed_cls = set(next(f["terms"]["classification"] for f in filters if "terms" in f))
            qvec = knn_emb["vector"]
            k_val = int(knn_emb.get("k", payload.get("size", 5)))
            if len(qvec) != props["embedding"]["dimension"]:
                return httpx.Response(400, json={"error": "query vector dimension mismatch"})

            # Pre-filter BEFORE selecting top-k so other tenants' vectors never crowd out results
            hits: list[dict[str, Any]] = []
            for doc_id, doc in self.docs[index_name].items():
                if doc["tenant_id"] != tenant_id or doc["classification"] not in allowed_cls:
                    continue
                dot = sum(a * b for a, b in zip(qvec, tuple(doc["embedding"]), strict=True))
                raw_cos = max(-1.0, min(1.0, dot))
                os_score = (1.0 + raw_cos) / 2.0
                if os_score >= min_score:
                    hits.append({"_id": doc_id, "_score": os_score, "_source": doc})
            hits.sort(key=lambda h: -h["_score"])
            return httpx.Response(200, json={"hits": {"hits": hits[:k_val]}})

        return httpx.Response(404, json={"error": "not found"})


@pytest.mark.integration
def test_clean_opensearch_index_mapping_prefilter_and_tenant_isolation() -> None:
    cfg = load_rag_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "RAG_VECTOR_BACKEND": "opensearch",
            "RAG_OPENSEARCH_ENDPOINT": "https://search-eaipe.ap-south-1.es.amazonaws.com",
            "RAG_OPENSEARCH_INDEX": "clean-rag-idx",
            "RAG_EMBEDDING_MODEL_ID": "amazon.titan-embed-text-v2:0",
            "RAG_OPENSEARCH_VERSION": "2.13",
        }
    )
    assert cfg.embedding_dim == 1024
    assert cfg.opensearch_version == "2.13"

    sim = _CleanOpenSearchIndexSimulator()
    client = httpx.Client(transport=httpx.MockTransport(sim.handler))
    creds = Credentials("AKIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY")
    os_index = OpenSearchVectorIndex(cfg, http_client=client, credentials=creds)
    app = create_rag_app(cfg, vector_index=os_index)
    api = TestClient(app)

    # First ingest against clean index creates lucene + cosinesimil mapping (pre-filter capable)
    assert (
        api.post(
            "/documents/ingest",
            json={
                "tenant_id": "tenant-alpha",
                "doc_id": "alpha-policy",
                "title": "Alpha Encryption Standard",
                "content_type": "text/markdown",
                "content": "Alpha confidential key rotation runs every 30 days using KMS CMK.",
                "classification": "internal",
            },
        ).status_code
        == 200
    )
    assert (
        api.post(
            "/documents/ingest",
            json={
                "tenant_id": "tenant-alpha",
                "doc_id": "alpha-rotation-2",
                "title": "Alpha KMS Envelope Guide",
                "content_type": "text/markdown",
                "content": "Alpha envelope encryption uses KMS CMK rotation every 30 days.",
                "classification": "internal",
            },
        ).status_code
        == 200
    )
    # Saturate tenant-beta with 5 same-topic docs so post-filter would starve alpha
    for idx in range(5):
        assert (
            api.post(
                "/documents/ingest",
                json={
                    "tenant_id": "tenant-beta",
                    "doc_id": f"beta-doc-{idx}",
                    "title": f"Beta Secret Policy {idx}",
                    "content_type": "text/markdown",
                    "content": "Alpha confidential key rotation runs every 30 days using KMS CMK.",
                    "classification": "internal",
                },
            ).status_code
            == 200
        )

    mapping = sim.indices["clean-rag-idx"]
    assert mapping["settings"]["index"]["knn"] is True
    assert mapping["mappings"]["properties"]["embedding"] == {
        "type": "knn_vector",
        "dimension": 1024,
        "method": {"name": "hnsw", "space_type": "cosinesimil", "engine": "lucene"},
    }
    assert mapping["mappings"]["properties"]["tenant_id"] == {"type": "keyword"}
    assert mapping["mappings"]["properties"]["classification"] == {"type": "keyword"}
    assert mapping["mappings"]["properties"]["doc_id"] == {"type": "keyword"}

    # Pre-filtering returns full k=2 hits for restrictive tenant-alpha despite 5 beta docs
    assert cos_sim_to_opensearch_min_score(0.15) == pytest.approx(0.575, abs=1e-5)
    q_alpha = api.post(
        "/rag/retrieve",
        json={
            "tenant_id": "tenant-alpha",
            "query": "Alpha key rotation KMS CMK 30 days",
            "top_k": 2,
            "min_similarity": 0.15,
        },
    )
    assert q_alpha.status_code == 200
    assert q_alpha.json()["answered"] is True
    assert len(q_alpha.json()["citations"]) == 2
    assert {c["doc_id"] for c in q_alpha.json()["citations"]} == {
        "alpha-policy",
        "alpha-rotation-2",
    }

    # Orthogonal query returns no_answer (not leaked by 0.5 OpenSearch cosinesimil floor)
    q_ortho = api.post(
        "/rag/retrieve",
        json={
            "tenant_id": "tenant-alpha",
            "query": "quantum superconductor lattice phonon",
            "top_k": 5,
            "min_similarity": 0.15,
        },
    )
    assert q_ortho.status_code == 200
    assert q_ortho.json()["answered"] is False

    # Negative cross-tenant isolation
    q_cross = api.post(
        "/rag/retrieve",
        json={
            "tenant_id": "tenant-gamma",
            "query": "Alpha key rotation KMS CMK 30 days",
            "top_k": 5,
            "min_similarity": 0.05,
        },
    )
    assert q_cross.status_code == 200
    assert q_cross.json()["answered"] is False
    assert q_cross.json()["citations"] == []

    # Reject pre-filter-incapable OpenSearch <2.9 (1.3) cleanly
    os1_cfg = load_rag_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "RAG_VECTOR_BACKEND": "opensearch",
            "RAG_OPENSEARCH_ENDPOINT": "https://search-eaipe.ap-south-1.es.amazonaws.com",
            "RAG_OPENSEARCH_INDEX": "clean-rag-idx",
            "RAG_EMBEDDING_MODEL_ID": "deterministic-hash-64",
            "RAG_OPENSEARCH_VERSION": "1.3",
        }
    )
    with pytest.raises(IndexUnavailableError):
        OpenSearchVectorIndex(os1_cfg, http_client=client, credentials=creds).ensure_index_mapping()

    with pytest.raises(RagConfigError):
        load_rag_settings(
            env_overrides={
                "RAG_EMBEDDING_MODEL_ID": "amazon.titan-embed-text-v2:0",
                "RAG_EMBEDDING_DIM": "64",
            }
        )


@pytest.mark.integration
def test_restart_reingest_deletes_old_versions_and_stale_classification() -> None:
    cfg = load_rag_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "RAG_VECTOR_BACKEND": "opensearch",
            "RAG_OPENSEARCH_ENDPOINT": "https://search-eaipe.ap-south-1.es.amazonaws.com",
            "RAG_OPENSEARCH_INDEX": "restart-idx",
            "RAG_OPENSEARCH_VERSION": "2.13",
        }
    )
    sim = _CleanOpenSearchIndexSimulator()
    client = httpx.Client(transport=httpx.MockTransport(sim.handler))
    creds = Credentials("AKIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY")

    def _vec(val: float) -> tuple[float, ...]:
        v = [0.0] * 64
        v[0] = val
        return tuple(v)

    idx1 = OpenSearchVectorIndex(cfg, http_client=client, credentials=creds)
    c_old_a = IndexedChunk(
        chunk_id="t1:doc-1:v1:c000",
        tenant_id="t1",
        doc_id="doc-1",
        doc_version=1,
        chunk_index=0,
        title="Policy v1",
        text="Old internal paragraph 1",
        classification="internal",
        source_uri="s3://b/doc-1",
        embedding=_vec(1.0),
    )
    c_old_b = IndexedChunk(
        chunk_id="t1:doc-1:v1:c001",
        tenant_id="t1",
        doc_id="doc-1",
        doc_version=1,
        chunk_index=1,
        title="Policy v1",
        text="Old internal paragraph 2",
        classification="internal",
        source_uri="s3://b/doc-1",
        embedding=_vec(1.0),
    )
    assert idx1.upsert_document_chunks("t1", "doc-1", [c_old_a, c_old_b]) == 0

    # Simulate process restart: brand-new OpenSearchVectorIndex has empty _known_chunk_ids
    idx2 = OpenSearchVectorIndex(cfg, http_client=client, credentials=creds)
    c_new = IndexedChunk(
        chunk_id="t1:doc-1:v2:c000",
        tenant_id="t1",
        doc_id="doc-1",
        doc_version=2,
        chunk_index=0,
        title="Policy v2",
        text="New restricted content",
        classification="restricted",
        source_uri="s3://b/doc-1",
        embedding=_vec(1.0),
    )
    deleted = idx2.upsert_document_chunks("t1", "doc-1", [c_new])
    assert deleted == 2

    # Old "internal" v1 chunks must no longer appear under "internal" search
    internal_hits = idx2.search(
        "t1", _vec(1.0), {"public", "internal"}, top_k=5, min_similarity=0.1
    )
    assert internal_hits == []

    # Only new "restricted" v2 chunk remains
    restricted_hits = idx2.search("t1", _vec(1.0), {"restricted"}, top_k=5, min_similarity=0.1)
    assert [c.chunk_id for c, _ in restricted_hits] == ["t1:doc-1:v2:c000"]


@pytest.mark.integration
def test_bedrock_embedder_invokes_titan_v2_and_normalizes_vector() -> None:
    cfg = load_rag_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "RAG_EMBEDDING_BACKEND": "bedrock",
            "RAG_EMBEDDING_MODEL_ID": "amazon.titan-embed-text-v2:0",
        }
    )
    captured: dict[str, Any] = {}

    class _FakeBedrockRuntime:
        def invoke_model(self, **kwargs: Any) -> dict[str, Any]:
            captured.update(kwargs)
            vec = [0.0] * 1024
            vec[0] = 3.0
            vec[1] = 4.0
            return {"body": json.dumps({"embedding": vec}).encode("utf-8")}

    embedder = BedrockEmbedder(cfg, client=_FakeBedrockRuntime())
    vec = embedder.embed("Enterprise encryption key policy")
    assert len(vec) == 1024
    assert vec[0] == pytest.approx(0.6, abs=1e-5)
    assert vec[1] == pytest.approx(0.8, abs=1e-5)
    assert captured["modelId"] == "amazon.titan-embed-text-v2:0"
    req_body = json.loads(captured["body"])
    assert req_body == {
        "inputText": "Enterprise encryption key policy",
        "dimensions": 1024,
        "normalize": True,
    }


@pytest.mark.integration
def test_opensearch_document_version_continues_after_restart() -> None:
    cfg = load_rag_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "RAG_VECTOR_BACKEND": "opensearch",
            "RAG_OPENSEARCH_ENDPOINT": "https://search-eaipe.ap-south-1.es.amazonaws.com",
            "RAG_OPENSEARCH_INDEX": "version-idx",
            "RAG_OPENSEARCH_VERSION": "2.13",
        }
    )
    sim = _CleanOpenSearchIndexSimulator()
    client = httpx.Client(transport=httpx.MockTransport(sim.handler))
    creds = Credentials("AKIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY")

    versions = []
    for content in ("Policy text one", "Policy text two", "Policy text three"):
        # Each pass is a new process: local state is empty, the index is shared.
        index = OpenSearchVectorIndex(cfg, http_client=client, credentials=creds)
        ingestion = create_rag_app(cfg, vector_index=index).state.container.ingestion
        response = ingestion.ingest(
            IngestDocumentRequest(
                tenant_id="t1", doc_id="doc-1", title="Policy", content=content
            )
        )
        versions.append(response.doc_version)

    assert versions == [1, 2, 3]
    assert {doc["doc_version"] for doc in sim.docs["version-idx"].values()} == {3}
