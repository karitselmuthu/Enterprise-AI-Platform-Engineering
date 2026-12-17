"""Failover tests for transparent origin fallback when cache is degraded."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.failover
def test_fail_open_serves_from_origin_during_cache_outage(client: TestClient) -> None:
    req = {"tenant_id": "acme-fin", "namespace": "policy", "resource_key": "sla-tier-gold"}
    client.post("/workload/read", json=req)

    assert client.post("/cache/toggle", json={"available": False}).status_code == 200
    assert client.get("/ready").json()["checks"]["cache"] == "degraded_fail_open"

    fallback_res = client.post("/workload/read", json=req)
    assert fallback_res.status_code == 200
    body = fallback_res.json()
    assert body["cache_hit"] is False
    assert body["cache_fallback"] is True

    metrics = client.get("/metrics").json()
    assert metrics["fallbacks"] == 1
    assert metrics["cache_available"] is False
