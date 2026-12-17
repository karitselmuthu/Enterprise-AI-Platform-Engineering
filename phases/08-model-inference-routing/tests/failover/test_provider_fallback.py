"""Failover tests for automatic fallback transitions on primary provider faults."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.failover
def test_approved_fallback_chain_recovers_from_every_primary_fault(client: TestClient) -> None:
    scenarios = json.loads((FIXTURES_DIR / "synthetic" / "providers.json").read_text("utf-8"))[
        "fault_scenarios"
    ]
    for case in scenarios:
        client.post(
            "/providers/toggle",
            json={"model_id": case["model_id"], "fault_mode": case["fault_mode"]},
        )
        res = client.post(
            "/inference/complete",
            json={
                "tenant_id": "acme-fin",
                "task_class": "reasoning",
                "allow_fallback": True,
                "prompt": "Analyze regional failover safety.",
            },
        )
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["fallback_used"] is True
        assert body["routed_model"] == case["expected_fallback"]
        assert body["attempt_history"][0]["status"] == "FAILED"
        assert body["attempt_history"][1]["status"] == "SUCCEEDED"
