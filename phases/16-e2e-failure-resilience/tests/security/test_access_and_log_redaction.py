"""Security tests verifying access denial, production fault lock, and log scrubbing."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.security
def test_production_environment_blocks_faults_and_scrubs_secrets(
    prod_resilience_client: TestClient,
    resilience_client: TestClient,
) -> None:
    faults = json.loads((FIXTURES / "synthetic" / "fault-scenarios.json").read_text("utf-8"))
    blocked = prod_resilience_client.post(
        "/resilience/execute", json=faults["transient_task_error"]
    )
    assert blocked.status_code == 403
    assert blocked.json()["detail"]["error_code"] == "FAULT_INJECTION_DISABLED"

    denied = json.loads((FIXTURES / "invalid" / "denied-access.json").read_text("utf-8"))
    res = resilience_client.post("/resilience/execute", json=denied).json()
    assert res["state"] == "FAILED"
    assert res["reason_code"] == "ACCESS_DENIED"
    assert res["artifact_written"] is False

    # Confirm log scrubbing adapter redacts secret fields
    adapter = resilience_client.app.state.container.adapter  # type: ignore[attr-defined]
    ev = adapter.emit_log(
        execution_id="exec-sec-1",
        correlation_id="corr-sec-1",
        idempotency_key="idem-sec-1",
        step="SecurityCheck",
        state="FAILED",
        reason_code="ACCESS_DENIED",
        details={"token": "top-secret-value", "role": "unauthorized"},
    )
    assert ev["details"]["token"] == "[REDACTED]"
    assert ev["details"]["role"] == "unauthorized"
