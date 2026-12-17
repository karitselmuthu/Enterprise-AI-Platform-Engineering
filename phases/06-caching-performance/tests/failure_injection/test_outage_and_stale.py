"""Failure-injection tests for cache outage (fail-closed) and stale-cache hazard."""

import pytest
from application.main import create_cache_app
from config.settings import load_cache_settings
from fastapi.testclient import TestClient


@pytest.mark.failure_injection
def test_cache_outage_fail_closed_returns_503() -> None:
    cfg = load_cache_settings(
        env_overrides={"CACHE_FAIL_OPEN": "false", "CACHE_ORIGIN_DELAY_MS": "2.0"}
    )
    with TestClient(create_cache_app(settings=cfg)) as client:
        assert client.post("/cache/toggle", json={"available": False}).status_code == 200
        assert client.get("/ready").status_code == 503

        res = client.post(
            "/workload/read",
            json={"tenant_id": "acme-fin", "namespace": "policy", "resource_key": "sla-tier-gold"},
        )
        assert res.status_code == 503
        assert res.json()["error_code"] == "CACHE_UNAVAILABLE"


@pytest.mark.failure_injection
def test_skip_invalidation_causes_observable_stale_cache_until_manual_purge(
    client: TestClient,
) -> None:
    read_req = {"tenant_id": "acme-fin", "namespace": "policy", "resource_key": "stale-demo"}
    v1 = client.post("/workload/read", json=read_req).json()
    assert v1["origin_version"] == 1

    upd = client.put(
        "/workload/origin",
        json={
            "tenant_id": "acme-fin",
            "namespace": "policy",
            "resource_key": "stale-demo",
            "value": {"tier": "v2"},
            "skip_invalidation": True,
        },
    ).json()
    assert upd["origin_version"] == 2
    assert upd["cache_invalidated"] is False

    stale = client.post("/workload/read", json=read_req).json()
    assert stale["cache_hit"] is True
    assert stale["origin_version"] == 1

    purged = client.post(
        "/cache/invalidate",
        json={"tenant_id": "acme-fin", "namespace": "policy", "resource_key": "stale-demo"},
    ).json()
    assert purged["removed_count"] == 1

    fresh = client.post("/workload/read", json=read_req).json()
    assert fresh["cache_hit"] is False
    assert fresh["origin_version"] == 2
