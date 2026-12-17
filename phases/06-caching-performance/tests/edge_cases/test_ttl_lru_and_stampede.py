"""Edge-case tests for TTL expiration, LRU eviction, and single-flight stampede control."""

import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from application.main import create_cache_app
from config.settings import load_cache_settings
from fastapi.testclient import TestClient


@pytest.mark.edge_case
def test_ttl_expiration_triggers_origin_refresh() -> None:
    cfg = load_cache_settings(env_overrides={"CACHE_ORIGIN_DELAY_MS": "2.0"})
    with TestClient(create_cache_app(settings=cfg)) as client:
        req = {
            "tenant_id": "acme-fin",
            "namespace": "policy",
            "resource_key": "short-ttl",
            "ttl_seconds": 0.05,
        }
        r1 = client.post("/workload/read", json=req).json()
        assert r1["cache_hit"] is False

        time.sleep(0.08)
        r2 = client.post("/workload/read", json=req).json()
        assert r2["cache_hit"] is False
        metrics = client.get("/metrics").json()
        assert metrics["expirations"] == 1
        assert metrics["origin_calls"] == 2


@pytest.mark.edge_case
def test_lru_eviction_removes_least_recently_used_key() -> None:
    cfg = load_cache_settings(
        env_overrides={"CACHE_MAX_ENTRIES": "2", "CACHE_ORIGIN_DELAY_MS": "1.0"}
    )
    with TestClient(create_cache_app(settings=cfg)) as client:
        client.post(
            "/workload/read",
            json={"tenant_id": "t1", "namespace": "p", "resource_key": "k1"},
        )
        client.post(
            "/workload/read",
            json={"tenant_id": "t1", "namespace": "p", "resource_key": "k2"},
        )
        # Access k1 again so k2 becomes least recently used.
        assert (
            client.post(
                "/workload/read",
                json={"tenant_id": "t1", "namespace": "p", "resource_key": "k1"},
            ).json()["cache_hit"]
            is True
        )
        # Insert k3 -> evicts k2.
        client.post(
            "/workload/read",
            json={"tenant_id": "t1", "namespace": "p", "resource_key": "k3"},
        )
        assert (
            client.post(
                "/workload/read",
                json={"tenant_id": "t1", "namespace": "p", "resource_key": "k1"},
            ).json()["cache_hit"]
            is True
        )
        assert (
            client.post(
                "/workload/read",
                json={"tenant_id": "t1", "namespace": "p", "resource_key": "k2"},
            ).json()["cache_hit"]
            is False
        )
        assert client.get("/metrics").json()["evictions"] >= 1


@pytest.mark.edge_case
def test_singleflight_prevents_cache_stampede_on_cold_key() -> None:
    cfg = load_cache_settings(
        env_overrides={"CACHE_ORIGIN_DELAY_MS": "25.0", "CACHE_SINGLEFLIGHT_ENABLED": "true"}
    )
    with TestClient(create_cache_app(settings=cfg)) as client:
        payload = {"tenant_id": "t1", "namespace": "policy", "resource_key": "hot-cold-key"}

        def do_read() -> dict[str, object]:
            return client.post("/workload/read", json=payload).json()

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: do_read(), range(8)))

        assert all(r["cache_key"] == "t1:policy:hot-cold-key" for r in results)
        metrics = client.get("/metrics").json()
        assert metrics["origin_calls"] == 1
        assert metrics["misses"] == 1
        assert metrics["hits"] == 7
