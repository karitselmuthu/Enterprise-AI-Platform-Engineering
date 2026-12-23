"""Clean-index integration test for OpenSearch mapping, knn search, and tenant isolation."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
from application.main import create_rag_app
from botocore.credentials import Credentials
from config.settings import RagConfigError, load_rag_settings
from fastapi.testclient import TestClient
from handlers.embedder import cosine_similarity
from handlers.vector_store import IndexUnavailableError, OpenSearchVectorIndex


class _CleanOpenSearchIndexSimulator:
    """Enforces clean-index creation, knn dimension match, and keyword tenant/ACL filters."""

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
            self.indices[index_name] = body
            self.docs.setdefault(index_name, {})
            return httpx.Response(200, json={"acknowledged": True, "index": index_name})

        if request.url.path.endswith("/_mapping") and request.method == "PUT":
            body = json.loads(request.content.decode("utf-8"))
            props = self.indices[index_name]["mappings"]["properties"]
            props.update(body["properties"])
            return httpx.Response(200, json={"acknowledged": True})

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

            payload = json.loads(request.content.decode("utf-8"))
            min_score = float(payload.get("min_score", 0.0))
            filters = payload["query"]["bool"]["filter"]
            tenant_id = next(f["term"]["tenant_id"] for f in filters if "term" in f)
            allowed_cls = set(next(f["terms"]["classification"] for f in filters if "terms" in f))
            qvec = payload["query"]["bool"]["must"][0]["knn"]["embedding"]["vector"]
            if len(qvec) != props["embedding"]["dimension"]:
                return httpx.Response(400, json={"error": "query vector dimension mismatch"})

            hits: list[dict[str, Any]] = []
            for doc_id, doc in self.docs[index_name].items():
                if doc["tenant_id"] != tenant_id or doc["classification"] not in allowed_cls:
                    continue
                sim = cosine_similarity(tuple(qvec), tuple(doc["embedding"]))
                if sim >= min_score:
                    hits.append({"_id": doc_id, "_score": sim, "_source": doc})
            hits.sort(key=lambda h: -h["_score"])
            return httpx.Response(200, json={"hits": {"hits": hits[: int(payload.get("size", 5))]}})

        return httpx.Response(404, json={"error": "not found"})


@pytest.mark.integration
def test_clean_opensearch_index_mapping_vector_search_and_tenant_isolation() -> None:
    cfg = load_rag_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "RAG_VECTOR_BACKEND": "opensearch",
            "RAG_OPENSEARCH_ENDPOINT": "https://search-eaipe.ap-south-1.es.amazonaws.com",
            "RAG_OPENSEARCH_INDEX": "clean-rag-idx",
            "RAG_EMBEDDING_MODEL_ID": "amazon.titan-embed-text-v2:0",
            "RAG_OPENSEARCH_VERSION": "2.17",
        }
    )
    assert cfg.embedding_dim == 1024

    sim = _CleanOpenSearchIndexSimulator()
    client = httpx.Client(transport=httpx.MockTransport(sim.handler))
    creds = Credentials("AKIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY")
    os_index = OpenSearchVectorIndex(cfg, http_client=client, credentials=creds)
    app = create_rag_app(cfg, vector_index=os_index)
    api = TestClient(app)

    # First ingest against clean (missing) index idempotently creates derived mapping
    res_a = api.post(
        "/documents/ingest",
        json={
            "tenant_id": "tenant-alpha",
            "doc_id": "alpha-policy",
            "title": "Alpha Encryption Standard",
            "content_type": "text/markdown",
            "content": "Alpha confidential key rotation runs every 30 days using KMS CMK.",
            "classification": "internal",
        },
    )
    assert res_a.status_code == 200

    res_b = api.post(
        "/documents/ingest",
        json={
            "tenant_id": "tenant-beta",
            "doc_id": "beta-secret",
            "title": "Beta Secret Policy",
            "content_type": "text/markdown",
            "content": "Beta vault master secret phrase alpha-canary-9991.",
            "classification": "internal",
        },
    )
    assert res_b.status_code == 200

    # Verify derived index mapping
    mapping = sim.indices["clean-rag-idx"]
    assert mapping["settings"]["index"]["knn"] is True
    assert mapping["mappings"]["properties"]["embedding"] == {
        "type": "knn_vector",
        "dimension": 1024,
        "method": {"name": "hnsw", "space_type": "cosinesimil", "engine": "faiss"},
    }
    assert mapping["mappings"]["properties"]["tenant_id"] == {"type": "keyword"}
    assert mapping["mappings"]["properties"]["classification"] == {"type": "keyword"}
    assert mapping["mappings"]["properties"]["doc_id"] == {"type": "keyword"}

    # Positive vector search for tenant-alpha finds only tenant-alpha doc
    q_alpha = api.post(
        "/rag/retrieve",
        json={
            "tenant_id": "tenant-alpha",
            "query": "Alpha key rotation KMS CMK 30 days",
            "top_k": 5,
            "min_similarity": 0.1,
        },
    )
    assert q_alpha.status_code == 200
    assert q_alpha.json()["answered"] is True
    assert {c["doc_id"] for c in q_alpha.json()["citations"]} == {"alpha-policy"}

    # Negative cross-tenant isolation: tenant-alpha querying tenant-beta's doc returns 0 hits
    q_cross = api.post(
        "/rag/retrieve",
        json={
            "tenant_id": "tenant-alpha",
            "query": "Beta vault master secret phrase alpha-canary-9991",
            "top_k": 5,
            "min_similarity": 0.05,
        },
    )
    assert q_cross.status_code == 200
    assert q_cross.json()["answered"] is False
    assert q_cross.json()["citations"] == []

    # OpenSearch 1.x derives nmslib engine and detects pre-existing incompatible dimension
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
    os1_index = OpenSearchVectorIndex(os1_cfg, http_client=client, credentials=creds)
    engine = os1_index.build_index_definition()["mappings"]["properties"]["embedding"]["method"][
        "engine"
    ]
    assert engine == "nmslib"
    with pytest.raises(IndexUnavailableError):
        os1_index.ensure_index_mapping()

    with pytest.raises(RagConfigError):
        load_rag_settings(
            env_overrides={
                "RAG_EMBEDDING_MODEL_ID": "amazon.titan-embed-text-v2:0",
                "RAG_EMBEDDING_DIM": "64",
            }
        )
