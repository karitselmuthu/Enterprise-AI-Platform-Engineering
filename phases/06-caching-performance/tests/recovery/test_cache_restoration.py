"""Recovery tests verifying cache re-warming after outage resolution."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.recovery
def test_cache_recovers_after_outage_and_serves_warm_hits_again(client: TestClient) -> None:
    req = {"tenant_id": "acme-fin", "namespace": "policy", "resource_key": "recover-key"}

    client.post("/cache/toggle", json={"available": False})
    degraded = client.post("/workload/read", json=req).json()
    assert degraded["cache_fallback"] is True

    client.post("/cache/toggle", json={"available": True})
    assert client.get("/ready").json()["checks"]["cache"] == "ok"

    rewarm_miss = client.post("/workload/read", json=req).json()
    assert rewarm_miss["cache_hit"] is False
    assert rewarm_miss["cache_fallback"] is False

    warm_hit = client.post("/workload/read", json=req).json()
    assert warm_hit["cache_hit"] is True
