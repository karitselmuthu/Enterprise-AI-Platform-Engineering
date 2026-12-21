"""Negative Gate E tests verifying ingress/RBAC blocks stop execution cleanly."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def test_unauthorized_jwt_and_disallowed_tool_short_circuit_safely(client: TestClient) -> None:
    cases = json.loads((FIXTURES / "invalid" / "denied-flows.json").read_text("utf-8"))
    for case in cases:
        resp = client.post("/platform/execute", json=case["payload"]).json()
        assert resp["status"] == "DENIED"
        assert resp["reason_code"] == case["expected_reason"]
        assert "09" not in resp["layers_executed"]
        assert "13" not in resp["layers_executed"]

    status = client.get("/platform/status").json()
    assert status["finops_summary"]["total_platform_spend_usd"] == 0.0
    assert status["telemetry_metrics"]["exported_count"] == len(cases)
