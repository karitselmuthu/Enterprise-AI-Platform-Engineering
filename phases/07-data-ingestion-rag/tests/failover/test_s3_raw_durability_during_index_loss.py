"""Failover/durability tests ensuring raw S3 documents survive failed index writes."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.failover
def test_raw_s3_document_persists_even_when_vector_index_fails(client: TestClient) -> None:
    client.post("/rag/toggle", json={"embedder_available": True, "index_available": False})

    res = client.post(
        "/documents/ingest",
        json={
            "tenant_id": "acme-fin",
            "doc_id": "durable-raw-doc",
            "title": "DR Runbook",
            "content_type": "text/plain",
            "content": "Standby region failover runs automated health verification.",
        },
    )
    assert res.status_code == 503
    assert res.json()["error_code"] == "INDEX_UNAVAILABLE"

    metrics = client.get("/metrics").json()
    assert metrics["raw_documents_stored"] == 1
    assert metrics["indexed_chunks"] == 0
    assert metrics["failed_ingestions"] == 1
