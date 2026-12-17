"""Recovery tests verifying reindex rebuilds index cleanly from raw S3 storage."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.recovery
def test_reindex_recovers_failed_ingestion_after_index_restored(client: TestClient) -> None:
    client.post("/rag/toggle", json={"embedder_available": True, "index_available": False})
    failed = client.post(
        "/documents/ingest",
        json={
            "tenant_id": "acme-fin",
            "doc_id": "recovery-policy",
            "title": "Recovery Policy",
            "content_type": "text/plain",
            "content": "Circuit breaker failover opens after five consecutive 503 errors.",
        },
    )
    assert failed.status_code == 503

    client.post("/rag/toggle", json={"embedder_available": True, "index_available": True})
    assert client.get("/ready").status_code == 200

    reidx = client.post("/documents/reindex", json={"tenant_id": "acme-fin"})
    assert reidx.status_code == 200
    assert reidx.json()["reindexed_documents"] == 1
    assert reidx.json()["total_chunks_indexed"] >= 1

    ret = client.post(
        "/rag/retrieve",
        json={"tenant_id": "acme-fin", "query": "circuit breaker failover consecutive 503"},
    )
    assert ret.status_code == 200
    assert ret.json()["answered"] is True
    assert ret.json()["citations"][0]["doc_id"] == "recovery-policy"
