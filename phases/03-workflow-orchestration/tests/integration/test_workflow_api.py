"""Integration tests for FastAPI orchestration probes and synthetic scenarios."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_probes_and_valid_workflow_fixtures(client: TestClient, fixtures_dir, load_jsonl) -> None:
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200
    assert client.get("/").status_code == 200

    for item in load_jsonl(fixtures_dir / "valid" / "workflows.jsonl"):
        resp = client.post("/executions", json=item)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["status"] == "SUCCEEDED"
        assert len(body["completed_steps"]) == 5

    listing = client.get("/executions")
    assert listing.status_code == 200
    assert len(listing.json()) == 4
    metrics = client.get("/metrics").json()
    assert metrics["total_executions"] == 4


@pytest.mark.integration
def test_synthetic_scenario_matrix(client: TestClient, fixtures_dir, load_json) -> None:
    scenarios = load_json(fixtures_dir / "synthetic" / "scenarios.json")
    for sc in scenarios:
        resp = client.post("/executions", json=sc["input"])
        body = resp.json()
        assert body["status"] == sc["expected_status"], f"{sc['id']}: {body}"
        fetched = client.get(f"/executions/{body['execution_id']}")
        assert fetched.status_code == 200
        assert fetched.json()["status"] == sc["expected_status"]
