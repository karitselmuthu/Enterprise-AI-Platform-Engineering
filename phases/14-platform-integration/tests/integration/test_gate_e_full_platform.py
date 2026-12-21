"""Gate E Full Platform Integration suite composing all 13 architecture layers."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.integration
def test_gate_e_full_13_layer_correlated_execution(client: TestClient) -> None:
    assert client.get("/health").json()["status"] == "healthy"
    ready = client.get("/ready").json()
    assert ready["status"] == "ready" and ready["layers"] == 13

    payload = json.loads((FIXTURES / "platform-flow" / "gate-e-valid.json").read_text("utf-8"))
    resp = client.post("/platform/execute", json=payload)
    assert resp.status_code == 200
    assert resp.headers["x-correlation-id"] == payload["correlation_id"]

    body = resp.json()
    assert body["status"] == "COMPLETED"
    assert body["reason_code"] == "GATE_E_COMPLETED"
    assert body["workflow_status"] == "SUCCEEDED"
    assert body["state_version"] == 1
    assert body["cache_hit"] is True
    assert body["routed_model"] in {"fast-lite", "balanced-std", "reasoning-pro"}
    assert body["eval_passed"] is True
    assert body["dr_region"] == "us-east-1"
    assert body["total_cost_usd"] > 0
    assert body["layers_executed"] == [
        "01",
        "10",
        "03",
        "02",
        "04",
        "05",
        "06",
        "07",
        "08",
        "09",
        "11",
        "12",
        "13",
    ]
    assert "oncall@acme.com" not in body["sanitized_output"]
    assert "[REDACTED_EMAIL]" in body["sanitized_output"]

    status = client.get("/platform/status").json()
    assert status["status"] == "ready"
    assert status["finops_summary"]["tenant_spend_usd"]["acme-fin"] == body["total_cost_usd"]
    assert status["telemetry_metrics"]["exported_count"] >= 1
