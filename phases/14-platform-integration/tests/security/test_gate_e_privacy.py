"""Security & privacy verification across the composed 13-layer Gate E flow."""

import json

from fastapi.testclient import TestClient


def test_jwt_and_pii_never_leak_into_telemetry_or_sanitized_output(client: TestClient) -> None:
    corr_id = "corr-gate-e-sec-privacy"
    res = client.post("/platform/execute", json={"correlation_id": corr_id}).json()
    assert res["status"] == "COMPLETED"
    assert "oncall@acme.com" not in res["sanitized_output"]

    obs_client = client.app.state.container.runtime.clients["11"]
    traces = obs_client.get("/telemetry/traces", params={"correlation_id": corr_id}).json()
    assert traces["count"] == 1
    assert traces["traces"][0]["attributes"]["authorization"] == "[REDACTED]"
    assert "oncall@acme.com" not in json.dumps(traces)
