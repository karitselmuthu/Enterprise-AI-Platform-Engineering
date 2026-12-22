"""Security & privacy tests ensuring bearer JWTs and PII are redacted across SDLC."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.security
def test_jwt_and_pii_never_leak_in_sdlc_outputs_or_traces(sdlc_client: TestClient) -> None:
    payload = json.loads((FIXTURES / "valid" / "execute-pipeline.json").read_text(encoding="utf-8"))
    corr_id = "corr-gate-f-sec-001"
    res = sdlc_client.post(
        "/sdlc/pipeline/execute",
        json={**payload, "correlation_id": corr_id},
    ).json()
    assert res["status"] == "COMPLETED"
    assert "release-bot@acme.com" not in res["sanitized_summary"]
    assert "[REDACTED_EMAIL]" in res["sanitized_summary"]

    obs_client = sdlc_client.app.state.container.orchestrator.bridge.clients["11"]
    traces = obs_client.get(f"/telemetry/traces?correlation_id={corr_id}").json()
    assert traces["count"] >= 1
    assert traces["traces"][0]["attributes"]["authorization"] == "[REDACTED]"
