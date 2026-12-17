"""Integration tests for state CRUD, memory CRUD, TTL expiry, and retention sweep."""

import time

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_state_and_memory_crud_persistence(
    client: TestClient, fixtures_dir, load_jsonl, load_json
) -> None:
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200
    assert client.get("/").status_code == 200

    for item in load_jsonl(fixtures_dir / "valid" / "state_records.jsonl"):
        tenant = item["tenant_id"]
        key = item["state_key"]
        body = {
            "data": item["data"],
            "expected_version": item["expected_version"],
            "ttl_seconds": item["ttl_seconds"],
        }
        put_res = client.put(f"/state/{tenant}/{key}", json=body)
        assert put_res.status_code == 200, put_res.text
        assert put_res.json()["version"] == 1
        got = client.get(f"/state/{tenant}/{key}")
        assert got.status_code == 200
        assert got.json()["data"] == item["data"]

    for entry in load_json(fixtures_dir / "synthetic" / "memories.json"):
        res = client.put(
            f"/memory/{entry['tenant_id']}/{entry['session_id']}",
            json={
                "memory_key": entry["memory_key"],
                "memory_type": entry["memory_type"],
                "content": entry["content"],
            },
        )
        assert res.status_code == 200

    listed = client.get("/memory/acme-fin/sess-01", params={"memory_type": "preference"})
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]["memory_key"] == "pref-region"

    deleted = client.delete("/memory/acme-fin/sess-01")
    assert deleted.status_code == 200
    assert deleted.json()["deleted_count"] == 2
    assert client.get("/memory/acme-fin/sess-01").json() == []


@pytest.mark.integration
def test_ttl_expiration_and_retention_sweep(client: TestClient) -> None:
    res = client.put(
        "/state/acme-fin/short-lived",
        json={"data": {"temp": True}, "ttl_seconds": 1},
    )
    assert res.status_code == 200
    mem = client.put(
        "/memory/acme-fin/temp-sess",
        json={"memory_key": "k1", "content": {"ephemeral": True}, "ttl_seconds": 1},
    )
    assert mem.status_code == 200

    time.sleep(1.05)
    sweep = client.post("/retention/sweep")
    assert sweep.status_code == 200
    assert sweep.json()["expired_state_removed"] >= 1
    assert sweep.json()["expired_memory_removed"] >= 1
    assert client.get("/state/acme-fin/short-lived").status_code == 404
