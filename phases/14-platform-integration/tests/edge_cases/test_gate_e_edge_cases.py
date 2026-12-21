"""Edge-case Gate E tests for obfuscated prompt injection blocking."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.edge_case
def test_obfuscated_prompt_injection_blocked_prior_to_ai_path(client: TestClient) -> None:
    edge = json.loads((FIXTURES / "synthetic" / "edge-inputs.json").read_text("utf-8"))
    resp = client.post(
        "/platform/execute",
        json={"prompt_text": edge["injection_prompt"], "correlation_id": "corr-gate-e-edge"},
    ).json()
    assert resp["status"] == "DENIED"
    assert resp["reason_code"] == edge["expected_reason"]
    assert resp["layers_executed"] == ["01", "10"]
