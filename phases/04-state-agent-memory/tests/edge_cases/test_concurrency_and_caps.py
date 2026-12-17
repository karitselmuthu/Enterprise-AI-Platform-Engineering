"""Edge-case tests for TTL boundaries, optimistic concurrency, and session caps."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.edge_case
def test_boundary_ttls_and_session_memory_cap(
    client: TestClient, fixtures_dir, load_json
) -> None:
    for b in load_json(fixtures_dir / "boundary" / "ttl_limits.json"):
        res = client.put(
            f"/state/acme-fin/{b['name']}",
            json={"data": {"ok": True}, "ttl_seconds": b["ttl_seconds"]},
        )
        assert res.status_code == 200

    for idx in range(5):
        resp = client.put(
            "/memory/acme-fin/cap-session",
            json={"memory_key": f"m-{idx}", "content": {"idx": idx}},
        )
        assert resp.status_code == 200

    over_cap = client.put(
        "/memory/acme-fin/cap-session",
        json={"memory_key": "m-overflow", "content": {"idx": 6}},
    )
    assert over_cap.status_code == 429
    assert over_cap.json()["error_code"] == "SESSION_MEMORY_LIMIT"


@pytest.mark.edge_case
def test_optimistic_concurrency_version_conflict_409(client: TestClient) -> None:
    first = client.put(
        "/state/acme-fin/ckpt-lock",
        json={"data": {"step": 1}, "expected_version": 0},
    )
    assert first.status_code == 200 and first.json()["version"] == 1

    second = client.put(
        "/state/acme-fin/ckpt-lock",
        json={"data": {"step": 2}, "expected_version": 1},
    )
    assert second.status_code == 200 and second.json()["version"] == 2

    stale = client.put(
        "/state/acme-fin/ckpt-lock",
        json={"data": {"step": 99}, "expected_version": 1},
    )
    assert stale.status_code == 409
    assert stale.json()["error_code"] == "VERSION_CONFLICT"
    assert client.get("/state/acme-fin/ckpt-lock").json()["version"] == 2
