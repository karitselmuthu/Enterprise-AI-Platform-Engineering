"""Security tests verifying strict tenant key isolation and prefix invalidation."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.security
def test_cache_keys_and_invalidation_are_strictly_tenant_isolated(client: TestClient) -> None:
    client.put(
        "/workload/origin",
        json={
            "tenant_id": "tenant-alpha",
            "namespace": "policy",
            "resource_key": "shared-name",
            "value": {"secret_tier": "alpha-only"},
        },
    )
    client.put(
        "/workload/origin",
        json={
            "tenant_id": "tenant-beta",
            "namespace": "policy",
            "resource_key": "shared-name",
            "value": {"secret_tier": "beta-only"},
        },
    )

    a_read = client.post(
        "/workload/read",
        json={"tenant_id": "tenant-alpha", "namespace": "policy", "resource_key": "shared-name"},
    ).json()
    b_read = client.post(
        "/workload/read",
        json={"tenant_id": "tenant-beta", "namespace": "policy", "resource_key": "shared-name"},
    ).json()

    assert a_read["cache_key"] == "tenant-alpha:policy:shared-name"
    assert b_read["cache_key"] == "tenant-beta:policy:shared-name"
    assert a_read["value"]["secret_tier"] == "alpha-only"
    assert b_read["value"]["secret_tier"] == "beta-only"

    purged = client.post(
        "/cache/invalidate",
        json={"tenant_id": "tenant-alpha", "all_for_tenant": True},
    ).json()
    assert purged["removed_count"] == 1

    # tenant-beta's cached entry must remain untouched.
    b_warm = client.post(
        "/workload/read",
        json={"tenant_id": "tenant-beta", "namespace": "policy", "resource_key": "shared-name"},
    ).json()
    assert b_warm["cache_hit"] is True
