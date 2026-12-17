"""Integration tests for Phase 06 cache-aside API lifecycle."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.integration
def test_root_health_ready_and_valid_fixture_reads(client: TestClient) -> None:
    assert client.get("/").status_code == 200
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/ready").json()["status"] == "ready"

    lines = (FIXTURES_DIR / "valid" / "reads.jsonl").read_text(encoding="utf-8").splitlines()
    for line in lines:
        payload = json.loads(line)
        first = client.post("/workload/read", json=payload)
        assert first.status_code == 200
        assert first.json()["cache_hit"] is False

        second = client.post("/workload/read", json=payload)
        assert second.status_code == 200
        assert second.json()["cache_hit"] is True
        assert second.json()["value"] == first.json()["value"]


@pytest.mark.integration
def test_origin_update_invalidates_and_refreshes_cache(client: TestClient) -> None:
    read_req = {
        "tenant_id": "acme-fin",
        "namespace": "policy",
        "resource_key": "sla-tier-gold",
        "use_cache": True,
    }
    first = client.post("/workload/read", json=read_req)
    assert first.status_code == 200
    assert first.json()["origin_version"] == 1

    warm = client.post("/workload/read", json=read_req)
    assert warm.json()["cache_hit"] is True

    updated = client.put(
        "/workload/origin",
        json={
            "tenant_id": "acme-fin",
            "namespace": "policy",
            "resource_key": "sla-tier-gold",
            "value": {"tier": "gold-v2", "max_latency_ms": 120},
            "skip_invalidation": False,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["origin_version"] == 2
    assert updated.json()["cache_invalidated"] is True

    refreshed = client.post("/workload/read", json=read_req)
    assert refreshed.status_code == 200
    assert refreshed.json()["cache_hit"] is False
    assert refreshed.json()["origin_version"] == 2
    assert refreshed.json()["value"]["tier"] == "gold-v2"
