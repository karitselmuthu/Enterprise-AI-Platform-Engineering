"""Failure-injection tests for throttling (429), timeout (504), unavailable (503) & malformed."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.failure_injection
def test_provider_faults_surface_typed_errors_when_fallback_disabled(
    client: TestClient,
) -> None:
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
                "allow_fallback": False,
                "prompt": "Evaluate reasoning outage propagation.",
            },
        )
        assert res.status_code == case["expected_status_no_fb"], res.text

    # Disabling all models marks readiness 503.
    for mid in ("fast-lite", "balanced-std", "reasoning-pro"):
        client.post("/providers/toggle", json={"model_id": mid, "fault_mode": "unavailable"})
    assert client.get("/ready").status_code == 503
