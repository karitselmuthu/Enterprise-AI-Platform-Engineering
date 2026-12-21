"""Security tests verifying sensitive attributes are scrubbed before persistence."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def test_sensitive_fields_never_stored_in_exported_traces(client: TestClient) -> None:
    sample = json.loads((FIXTURES / "synthetic" / "redaction-sample.json").read_text("utf-8"))
    resp = client.post(
        "/telemetry/traces",
        json={
            "correlation_id": "corr-sec-scrub",
            "layer": "10-security-governance",
            "operation": "secrets.read",
            "status": "OK",
            "latency_ms": 3.0,
            "prompt_version": "prompt-v1.2",
            "attributes": sample["sensitive_attributes"],
        },
    )
    assert resp.status_code == 200
    stored = client.get("/telemetry/traces", params={"correlation_id": "corr-sec-scrub"}).json()
    dumped = json.dumps(stored)
    assert "synthetic-secret" not in dumped
    assert "alice@example.com" not in dumped
    assert "123-45-6789" not in dumped
