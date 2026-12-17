"""Edge-case tests for multi-chunk overlap and stale document version eviction."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.edge_case
def test_multi_chunk_and_version_update_evicts_stale_chunks(client: TestClient) -> None:
    v1_body = (
        "Legacy policy section one describes 24 hour backup schedule across regional storage. "
        * 4
    )
    v1 = client.post(
        "/documents/ingest",
        json={
            "tenant_id": "acme-fin",
            "doc_id": "backup-policy",
            "title": "Backup Standard",
            "content_type": "text/plain",
            "content": v1_body,
        },
    )
    assert v1.status_code == 200
    assert v1.json()["doc_version"] == 1
    assert v1.json()["chunk_count"] >= 2
    old_chunk_count = v1.json()["chunk_count"]

    v2 = client.post(
        "/documents/ingest",
        json={
            "tenant_id": "acme-fin",
            "doc_id": "backup-policy",
            "title": "Backup Standard",
            "content_type": "text/plain",
            "content": "Updated standard mandates hourly immutable snapshots and 15 minute RPO.",
        },
    )
    assert v2.status_code == 200
    v2_data = v2.json()
    assert v2_data["doc_version"] == 2
    assert v2_data["stale_chunks_removed"] == old_chunk_count

    # Queries for retired v1 phrase must not retrieve obsolete v1 chunks; v2 appears on new terms.
    ret_new = client.post(
        "/rag/retrieve",
        json={"tenant_id": "acme-fin", "query": "hourly immutable snapshots RPO"},
    ).json()
    assert ret_new["answered"] is True
    assert all(hit["doc_version"] == 2 for hit in ret_new["hits"])
    assert "hourly immutable snapshots" in ret_new["context_text"]
