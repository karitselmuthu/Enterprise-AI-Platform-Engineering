"""Deterministic contract tests for Phase 07 OpenSearchVectorIndex & SigV4 transport."""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock, patch

import httpx
import pytest
from application.main import create_rag_app
from botocore.credentials import Credentials
from config.settings import RagConfigError, load_rag_settings
from fastapi.testclient import TestClient
from handlers.vector_store import (
    IndexedChunk,
    IndexUnavailableError,
    InMemoryVectorIndex,
    OpenSearchVectorIndex,
)


class _MockOpenSearchServer:
    """In-memory OpenSearch _bulk / _search / _count HTTP simulator for MockTransport."""

    def __init__(self) -> None:
        self.indices: dict[str, dict[str, Any]] = {}
        self.docs: dict[str, dict[str, Any]] = {}
        self.requests: list[httpx.Request] = []
        self.force_status: int | None = None
        self.force_bulk_errors: bool = False
        self.force_delete_failures_remaining: int = 0
        self.raise_connect_error: bool = False

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.raise_connect_error:
            raise httpx.ConnectError("simulated connection failure", request=request)
        if self.force_status is not None:
            return httpx.Response(self.force_status, json={"error": "forced"})

        path = request.url.path
        parts = [p for p in path.split("/") if p]
        index_name = parts[0] if parts else ""

        if len(parts) == 1 and request.method == "GET":
            if index_name not in self.indices:
                return httpx.Response(404, json={"error": {"type": "index_not_found_exception"}})
            return httpx.Response(200, json={index_name: self.indices[index_name]})

        if len(parts) == 1 and request.method == "PUT":
            payload = json.loads(request.content.decode("utf-8"))
            self.indices[index_name] = payload
            return httpx.Response(200, json={"acknowledged": True, "index": index_name})

        if path.endswith("/_mapping") and request.method == "PUT":
            payload = json.loads(request.content.decode("utf-8"))
            idx = self.indices.setdefault(index_name, {})
            props = idx.setdefault("mappings", {}).setdefault("properties", {})
            props.update(payload.get("properties", {}))
            return httpx.Response(200, json={"acknowledged": True})

        if path.endswith("/_delete_by_query") and request.method == "POST":
            if self.force_delete_failures_remaining > 0:
                self.force_delete_failures_remaining -= 1
                return httpx.Response(503, json={"error": "simulated delete timeout"})
            body = json.loads(request.content.decode("utf-8"))
            bool_q = body["query"]["bool"]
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
                for cid, doc in self.docs.items()
                if doc.get("tenant_id") == tenant_id
                and doc.get("doc_id") == doc_id
                and cid not in excluded_ids
            ]
            for cid in to_delete:
                self.docs.pop(cid, None)
            return httpx.Response(200, json={"deleted": len(to_delete)})

        if path.endswith("/_bulk"):
            if self.force_bulk_errors:
                return httpx.Response(200, json={"errors": True, "items": []})
            lines = [line for line in request.content.decode("utf-8").splitlines() if line.strip()]
            i = 0
            while i < len(lines):
                action = json.loads(lines[i])
                if "delete" in action:
                    self.docs.pop(action["delete"]["_id"], None)
                    i += 1
                elif "index" in action:
                    doc_id = action["index"]["_id"]
                    doc_body = json.loads(lines[i + 1])
                    self.docs[doc_id] = doc_body
                    i += 2
                else:
                    i += 1
            return httpx.Response(200, json={"errors": self.force_bulk_errors, "items": []})

        if path.endswith("/_search"):
            body = json.loads(request.content.decode("utf-8"))
            if body.get("size") == 0 and "aggs" in body:
                filters = body["query"]["bool"]["filter"]
                tenant_id = next(f["term"]["tenant_id"] for f in filters if "term" in f)
                doc_ids = set(next(f["terms"]["doc_id"] for f in filters if "terms" in f))
                max_by_doc: dict[str, int] = {}
                for doc in self.docs.values():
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
            knn_emb = body["query"]["knn"]["embedding"]
            filters = knn_emb["filter"]["bool"]["filter"]
            tenant_id = next(f["term"]["tenant_id"] for f in filters if "term" in f)
            allowed = set(next(f["terms"]["classification"] for f in filters if "terms" in f))
            q_vec = tuple(knn_emb["vector"])
            min_score = float(body.get("min_score", 0.0))
            size = int(knn_emb.get("k", body.get("size", 10)))

            hits = []
            for cid, doc in self.docs.items():
                if doc["tenant_id"] != tenant_id or doc["classification"] not in allowed:
                    continue
                dot = sum(a * b for a, b in zip(q_vec, tuple(doc["embedding"]), strict=True))
                raw_cos = max(-1.0, min(1.0, dot))
                os_score = (1.0 + raw_cos) / 2.0
                if os_score >= min_score:
                    hits.append({"_id": cid, "_score": os_score, "_source": doc})
            hits.sort(key=lambda h: (-h["_score"], h["_id"]))
            return httpx.Response(200, json={"hits": {"hits": hits[:size]}})

        if path.endswith("/_count"):
            return httpx.Response(200, json={"count": len(self.docs)})

        return httpx.Response(404, json={"error": "not found"})


def _sample_chunk(
    chunk_id: str,
    tenant_id: str = "acme-fin",
    doc_id: str = "doc-1",
    doc_version: int = 1,
    classification: str = "internal",
    vec: tuple[float, ...] = (1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
) -> IndexedChunk:
    return IndexedChunk(
        chunk_id=chunk_id,
        tenant_id=tenant_id,
        doc_id=doc_id,
        doc_version=doc_version,
        chunk_index=0,
        title="SLA Policy",
        text="Gold SLA 200ms P95",
        classification=classification,  # type: ignore[arg-type]
        source_uri="s3://bucket/doc-1",
        embedding=vec,
    )


@pytest.mark.unit
def test_rag_settings_vector_backend_and_s3_mirror_flags() -> None:
    default_cfg = load_rag_settings(env_overrides={})
    assert default_cfg.vector_backend == "memory"
    assert default_cfg.opensearch_index == "eaipe-phase07-chunks"
    assert default_cfg.enable_s3_mirror is False

    os_cfg = load_rag_settings(
        env_overrides={
            "RAG_VECTOR_BACKEND": "opensearch",
            "RAG_OPENSEARCH_ENDPOINT": "https://search-eaipe.us-east-1.es.amazonaws.com/",
            "RAG_OPENSEARCH_INDEX": "custom-chunks",
            "RAG_ENABLE_S3_MIRROR": "true",
        }
    )
    assert os_cfg.vector_backend == "opensearch"
    assert os_cfg.opensearch_endpoint == "https://search-eaipe.us-east-1.es.amazonaws.com"
    assert os_cfg.opensearch_index == "custom-chunks"
    assert os_cfg.enable_s3_mirror is True

    with pytest.raises(RagConfigError):
        load_rag_settings(env_overrides={"RAG_VECTOR_BACKEND": "pinecone"})
    with pytest.raises(RagConfigError):
        load_rag_settings(env_overrides={"RAG_EMBEDDING_BACKEND": "bedrock"})


@pytest.mark.unit
def test_opensearch_sigv4_bulk_search_tenant_acl_and_fail_closed() -> None:
    cfg = load_rag_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "RAG_VECTOR_BACKEND": "opensearch",
            "RAG_OPENSEARCH_ENDPOINT": "https://search-eaipe.us-east-1.es.amazonaws.com",
            "RAG_OPENSEARCH_INDEX": "eaipe-phase07-chunks",
        }
    )
    server = _MockOpenSearchServer()
    client = httpx.Client(transport=httpx.MockTransport(server.handler))
    creds = Credentials("AKIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY")
    index = OpenSearchVectorIndex(cfg, http_client=client, credentials=creds)

    c_v1_a = _sample_chunk("acme-fin:doc-1:v1:c000", doc_version=1, classification="internal")
    c_v1_b = _sample_chunk("acme-fin:doc-1:v1:c001", doc_version=1, classification="restricted")
    c_other = _sample_chunk("other-co:doc-9:v1:c000", tenant_id="other-co", doc_id="doc-9")

    assert index.upsert_document_chunks("acme-fin", "doc-1", [c_v1_a, c_v1_b]) == 0
    assert index.upsert_document_chunks("other-co", "doc-9", [c_other]) == 0
    assert index.count() == 3

    # Verify idempotent index creation and SigV4 authorization headers
    index_puts = [
        r
        for r in server.requests
        if r.method == "PUT" and r.url.path == "/eaipe-phase07-chunks"
    ]
    assert len(index_puts) == 1
    mapping_body = json.loads(index_puts[0].content.decode("utf-8"))
    emb_mapping = mapping_body["mappings"]["properties"]["embedding"]
    assert emb_mapping["type"] == "knn_vector"
    assert emb_mapping["dimension"] == cfg.embedding_dim
    assert mapping_body["mappings"]["properties"]["tenant_id"] == {"type": "keyword"}
    assert mapping_body["mappings"]["properties"]["classification"] == {"type": "keyword"}

    bulk_req = [r for r in server.requests if r.url.path.endswith("/_bulk")][0]
    assert bulk_req.url.path == "/eaipe-phase07-chunks/_bulk"
    assert bulk_req.headers["Authorization"].startswith("AWS4-HMAC-SHA256 ")
    assert "X-Amz-Date" in bulk_req.headers

    # Search enforces tenant_id + allowed_classifications + min_similarity
    q_vec = (1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    hits = index.search("acme-fin", q_vec, {"public", "internal"}, top_k=5, min_similarity=0.5)
    assert [c.chunk_id for c, _ in hits] == ["acme-fin:doc-1:v1:c000"]

    search_req = server.requests[-1]
    assert search_req.url.path == "/eaipe-phase07-chunks/_search"
    assert search_req.headers["Authorization"].startswith("AWS4-HMAC-SHA256 ")

    # Version eviction: re-upsert doc-1 with v2 -> removes both v1 chunks
    c_v2 = _sample_chunk("acme-fin:doc-1:v2:c000", doc_version=2, classification="internal")
    stale_removed = index.upsert_document_chunks("acme-fin", "doc-1", [c_v2])
    assert stale_removed == 2
    assert index.count() == 2

    # Fail closed on unavailable toggle
    index.set_available(False)
    assert index.is_available() is False
    with pytest.raises(IndexUnavailableError):
        index.search("acme-fin", q_vec, {"internal"}, top_k=3, min_similarity=0.1)
    with pytest.raises(IndexUnavailableError):
        index.upsert_document_chunks("acme-fin", "doc-1", [c_v2])
    index.set_available(True)

    # Fail closed on HTTP 503, bulk errors, and transport errors
    server.force_status = 503
    with pytest.raises(IndexUnavailableError):
        index.search("acme-fin", q_vec, {"internal"}, top_k=3, min_similarity=0.1)
    server.force_status = None

    server.force_bulk_errors = True
    c_v3_fail = _sample_chunk("acme-fin:doc-1:v3:c000", doc_version=3, classification="internal")
    with pytest.raises(IndexUnavailableError):
        index.upsert_document_chunks("acme-fin", "doc-1", [c_v3_fail])
    server.force_bulk_errors = False
    # Failed re-index must NOT delete prior v2 chunks
    preserved = index.search("acme-fin", q_vec, {"internal"}, top_k=5, min_similarity=0.5)
    assert [c.chunk_id for c, _ in preserved] == ["acme-fin:doc-1:v2:c000"]

    # Similarity 0.10 -> OpenSearch _score 0.55 MUST be filtered out by min_similarity=0.15 (0.575)
    vec_low = (0.10, (1.0 - 0.01) ** 0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    c_low = _sample_chunk(
        "acme-fin:doc-low:v1:c000", doc_id="doc-low", doc_version=1, vec=vec_low
    )
    index.upsert_document_chunks("acme-fin", "doc-low", [c_low])
    low_hits = index.search("acme-fin", q_vec, {"internal"}, top_k=5, min_similarity=0.15)
    assert [c.chunk_id for c, _ in low_hits] == ["acme-fin:doc-1:v2:c000"]
    all_hits = index.search("acme-fin", q_vec, {"internal"}, top_k=5, min_similarity=0.05)
    low_scores = {c.chunk_id: s for c, s in all_hits}
    assert low_scores["acme-fin:doc-low:v1:c000"] == pytest.approx(0.10, abs=1e-3)

    # Transient _delete_by_query failure recovers automatically on retry
    doc_cls = _sample_chunk(
        "acme-fin:doc-cls:v1:c000", doc_id="doc-cls", doc_version=1, classification="public"
    )
    index.upsert_document_chunks("acme-fin", "doc-cls", [doc_cls])
    server.force_delete_failures_remaining = 2
    doc_cls_v2 = _sample_chunk(
        "acme-fin:doc-cls:v2:c000", doc_id="doc-cls", doc_version=2, classification="restricted"
    )
    assert index.upsert_document_chunks("acme-fin", "doc-cls", [doc_cls_v2]) == 1
    assert server.force_delete_failures_remaining == 0

    # If delete fails permanently after write, stale public v2-1 NEVER leaks across restart
    doc_leak_v1 = _sample_chunk(
        "acme-fin:doc-leak:v1:c000", doc_id="doc-leak", doc_version=1, classification="public"
    )
    index.upsert_document_chunks("acme-fin", "doc-leak", [doc_leak_v1])
    server.force_delete_failures_remaining = 5
    doc_leak_v2 = _sample_chunk(
        "acme-fin:doc-leak:v2:c000", doc_id="doc-leak", doc_version=2, classification="restricted"
    )
    with pytest.raises(IndexUnavailableError):
        index.upsert_document_chunks("acme-fin", "doc-leak", [doc_leak_v2])
    server.force_delete_failures_remaining = 0

    fresh_index = OpenSearchVectorIndex(cfg, http_client=client, credentials=creds)
    public_hits = fresh_index.search("acme-fin", q_vec, {"public"}, top_k=5, min_similarity=0.5)
    assert [c.doc_id for c, _ in public_hits] == []
    restricted_hits = fresh_index.search(
        "acme-fin", q_vec, {"restricted"}, top_k=5, min_similarity=0.5
    )
    assert [c.chunk_id for c, _ in restricted_hits] == [
        "acme-fin:doc-cls:v2:c000",
        "acme-fin:doc-leak:v2:c000",
    ]

    server.raise_connect_error = True
    with pytest.raises(IndexUnavailableError):
        index.search("acme-fin", q_vec, {"internal"}, top_k=3, min_similarity=0.1)


@pytest.mark.unit
def test_rag_main_wiring_memory_default_and_opensearch_selection() -> None:
    default_app = create_rag_app(load_rag_settings(env_overrides={}))
    assert isinstance(default_app.state.container.vector_index, InMemoryVectorIndex)

    os_cfg = load_rag_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "RAG_VECTOR_BACKEND": "opensearch",
            "RAG_OPENSEARCH_ENDPOINT": "https://search-eaipe.us-east-1.es.amazonaws.com",
            "RAG_ENABLE_S3_MIRROR": "true",
        }
    )
    mock_s3 = MagicMock()
    server = _MockOpenSearchServer()
    http_client = httpx.Client(transport=httpx.MockTransport(server.handler))
    creds = Credentials("AKIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY")

    with patch("handlers.vector_store.boto3.client", return_value=mock_s3):
        # First check create_rag_app selects OpenSearchVectorIndex when vector_index is None
        auto_app = create_rag_app(os_cfg)
        assert isinstance(auto_app.state.container.vector_index, OpenSearchVectorIndex)

        # Then test full API roundtrip with mocked HTTP transport + S3 mirror
        os_index = OpenSearchVectorIndex(os_cfg, http_client=http_client, credentials=creds)
        wired_app = create_rag_app(os_cfg, vector_index=os_index)
        client = TestClient(wired_app)

        ing = client.post(
            "/documents/ingest",
            json={
                "tenant_id": "acme-fin",
                "doc_id": "sla-os-1",
                "title": "Gold SLA",
                "content_type": "text/markdown",
                "content": "Gold SLA guarantees 200ms P95 latency and 365 day audit logs.",
                "classification": "internal",
            },
        )
        assert ing.status_code == 200
        mock_s3.put_object.assert_called_once()

        ret = client.post(
            "/rag/retrieve",
            json={
                "tenant_id": "acme-fin",
                "query": "Gold SLA 200ms P95 latency",
                "top_k": 3,
                "min_similarity": 0.15,
            },
        )
        assert ret.status_code == 200
        assert ret.json()["answered"] is True
        assert ret.json()["citations"][0]["doc_id"] == "sla-os-1"
