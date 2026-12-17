"""Security tests verifying tenant isolation and classification ACL filtering."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.security
def test_tenant_and_restricted_classification_boundaries_enforced(client: TestClient) -> None:
    client.post(
        "/documents/ingest",
        json={
            "tenant_id": "tenant-alpha",
            "doc_id": "alpha-secret",
            "title": "Executive Merger Terms",
            "content_type": "text/plain",
            "content": "Confidential acquisition valuation is restricted to board members.",
            "classification": "restricted",
        },
    )
    client.post(
        "/documents/ingest",
        json={
            "tenant_id": "tenant-alpha",
            "doc_id": "alpha-public",
            "title": "Public API Guide",
            "content_type": "text/plain",
            "content": "Public API requests use TLS 1.3 and bearer tokens.",
            "classification": "public",
        },
    )

    # Default classification filter (["public", "internal"]) must hide "restricted" docs.
    unprivileged = client.post(
        "/rag/retrieve",
        json={
            "tenant_id": "tenant-alpha",
            "query": "Confidential acquisition valuation board members",
            "min_similarity": 0.25,
        },
    ).json()
    assert unprivileged["answered"] is False
    assert all(hit["doc_id"] != "alpha-secret" for hit in unprivileged["hits"])

    # Explicit restricted permission for tenant-alpha unlocks the doc.
    authorized = client.post(
        "/rag/retrieve",
        json={
            "tenant_id": "tenant-alpha",
            "query": "Confidential acquisition valuation board members",
            "allowed_classifications": ["public", "internal", "restricted"],
        },
    ).json()
    assert authorized["answered"] is True
    assert authorized["citations"][0]["doc_id"] == "alpha-secret"

    # Cross-tenant tenant-beta must never retrieve tenant-alpha documents even if privileged.
    cross_tenant = client.post(
        "/rag/retrieve",
        json={
            "tenant_id": "tenant-beta",
            "query": "Public API requests TLS 1.3",
            "allowed_classifications": ["public", "internal", "restricted"],
        },
    ).json()
    assert cross_tenant["answered"] is False
    assert cross_tenant["hits"] == []
