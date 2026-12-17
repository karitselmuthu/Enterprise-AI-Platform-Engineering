"""Recovery tests verifying primary restoration returns routing to original model."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.recovery
def test_restoring_primary_model_clears_fallback_routing(client: TestClient) -> None:
    client.post("/providers/toggle", json={"model_id": "reasoning-pro", "fault_mode": "timeout"})
    degraded = client.post(
        "/inference/complete",
        json={
            "tenant_id": "acme-fin",
            "task_class": "reasoning",
            "prompt": "Check recovery behavior.",
        },
    ).json()
    assert degraded["fallback_used"] is True
    assert degraded["routed_model"] == "balanced-std"

    client.post("/providers/toggle", json={"model_id": "reasoning-pro", "fault_mode": "ok"})
    assert client.get("/ready").json()["checks"]["available_models"] == "3"

    restored = client.post(
        "/inference/complete",
        json={
            "tenant_id": "acme-fin",
            "task_class": "reasoning",
            "prompt": "Check recovery behavior.",
        },
    ).json()
    assert restored["fallback_used"] is False
    assert restored["routed_model"] == "reasoning-pro"
