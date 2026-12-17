"""Performance tests measuring ingestion and grounded retrieval P95 latency."""

import math

import pytest
from fastapi.testclient import TestClient


def _p95(values: list[float]) -> float:
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1))
    return ordered[idx]


@pytest.mark.performance
def test_ingestion_and_retrieval_stay_within_latency_targets(client: TestClient) -> None:
    ingest_latencies: list[float] = []
    for i in range(15):
        res = client.post(
            "/documents/ingest",
            json={
                "tenant_id": "bench-tenant",
                "doc_id": f"policy-{i}",
                "title": f"Enterprise Policy {i}",
                "content_type": "text/plain",
                "content": (
                    f"Document {i} defines rate limiting quota, audit log encryption, and SLA "
                    "recovery procedures for enterprise API consumers."
                ),
            },
        )
        assert res.status_code == 200
        ingest_latencies.append(res.json()["latency_ms"])

    retrieve_latencies: list[float] = []
    for _ in range(25):
        ret = client.post(
            "/rag/retrieve",
            json={
                "tenant_id": "bench-tenant",
                "query": "audit log encryption and SLA recovery procedures",
                "top_k": 3,
            },
        )
        assert ret.status_code == 200
        assert ret.json()["answered"] is True
        retrieve_latencies.append(ret.json()["latency_ms"])

    assert _p95(ingest_latencies) < 100.0
    assert _p95(retrieve_latencies) < 50.0
