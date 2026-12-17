"""Failure-injection tests for embedding provider and vector index outages."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.failure_injection
def test_embedding_and_index_outages_return_503_and_mark_unready(client: TestClient) -> None:
    assert (
        client.post(
            "/rag/toggle",
            json={"embedder_available": False, "index_available": True},
        ).status_code
        == 200
    )
    assert client.get("/ready").status_code == 503

    ing_emb = client.post(
        "/documents/ingest",
        json={
            "tenant_id": "acme-fin",
            "doc_id": "emb-fail",
            "title": "Fail Embed",
            "content_type": "text/plain",
            "content": "Encryption key rotation requires KMS every 90 days.",
        },
    )
    assert ing_emb.status_code == 503
    assert ing_emb.json()["error_code"] == "EMBEDDING_UNAVAILABLE"

    assert (
        client.post(
            "/rag/toggle",
            json={"embedder_available": True, "index_available": False},
        ).status_code
        == 200
    )
    ret_idx = client.post(
        "/rag/retrieve",
        json={"tenant_id": "acme-fin", "query": "encryption key rotation"},
    )
    assert ret_idx.status_code == 503
    assert ret_idx.json()["error_code"] == "INDEX_UNAVAILABLE"
