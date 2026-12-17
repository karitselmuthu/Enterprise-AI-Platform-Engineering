"""Boundary integration tests: 04 State Management + 06 Caching (B-06)."""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_state_update_invalidates_and_refreshes_cache_cleanly(
    phase_loader, tmp_path: Path
) -> None:
    p4 = phase_loader(
        "04-state-agent-memory",
        {
            "application.main": ["create_state_app"],
            "config.settings": ["load_state_settings"],
        },
    )
    p6 = phase_loader(
        "06-caching-performance",
        {
            "application.main": ["create_cache_app"],
            "config.settings": ["load_cache_settings"],
        },
    )

    state_cfg = p4["load_state_settings"](
        env_overrides={
            "STATE_DB_PATH": str(tmp_path / "b06-primary.db"),
            "STATE_STANDBY_DB_PATH": str(tmp_path / "b06-standby.db"),
        }
    )
    cache_cfg = p6["load_cache_settings"](env_overrides={"CACHE_ORIGIN_DELAY_MS": "2.0"})

    with TestClient(p4["create_state_app"](state_cfg)) as state_client:
        state_reads = 0

        put_v1 = state_client.put(
            "/state/acme-fin/sla-tier-gold",
            headers={"X-Tenant-ID": "acme-fin"},
            json={"data": {"tier": "gold-v1", "max_latency_ms": 200}, "expected_version": 0},
        )
        assert put_v1.status_code == 200

        def _read_from_phase04(
            tenant_id: str, namespace: str, resource_key: str
        ) -> dict[str, Any]:
            nonlocal state_reads
            del namespace
            state_reads += 1
            resp = state_client.get(
                f"/state/{tenant_id}/{resource_key}",
                headers={"X-Tenant-ID": tenant_id},
            )
            assert resp.status_code == 200, resp.text
            return resp.json()

        with TestClient(
            p6["create_cache_app"](settings=cache_cfg, origin_reader=_read_from_phase04)
        ) as cache_client:
            read_req = {
                "tenant_id": "acme-fin",
                "namespace": "policy",
                "resource_key": "sla-tier-gold",
            }
            first = cache_client.post("/workload/read", json=read_req).json()
            assert first["cache_hit"] is False
            assert first["origin_version"] == 1
            assert first["value"]["tier"] == "gold-v1"
            assert state_reads == 1

            warm = cache_client.post("/workload/read", json=read_req).json()
            assert warm["cache_hit"] is True
            assert warm["origin_version"] == 1
            assert state_reads == 1

            # Update Phase 04 state -> version 2, then invalidate Phase 06 cache
            put_v2 = state_client.put(
                "/state/acme-fin/sla-tier-gold",
                headers={"X-Tenant-ID": "acme-fin"},
                json={"data": {"tier": "gold-v2", "max_latency_ms": 120}, "expected_version": 1},
            )
            assert put_v2.status_code == 200
            inv = cache_client.post("/cache/invalidate", json=read_req).json()
            assert inv["removed_count"] == 1

            refreshed = cache_client.post("/workload/read", json=read_req).json()
            assert refreshed["cache_hit"] is False
            assert refreshed["origin_version"] == 2
            assert refreshed["value"]["tier"] == "gold-v2"
            assert state_reads == 2

            warm_v2 = cache_client.post("/workload/read", json=read_req).json()
            assert warm_v2["cache_hit"] is True
            assert warm_v2["value"]["tier"] == "gold-v2"
            assert state_reads == 2
