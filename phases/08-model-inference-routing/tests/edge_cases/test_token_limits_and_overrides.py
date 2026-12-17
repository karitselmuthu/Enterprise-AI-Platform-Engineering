"""Edge-case tests for model token-limit upgrade fallback and output length capping."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.edge_case
def test_token_limit_upgrade_routes_to_larger_fallback_model(client: TestClient) -> None:
    res = client.post(
        "/inference/complete",
        json={
            "tenant_id": "acme-fin",
            "task_class": "classification",
            "preferred_model": "fast-lite",
            "max_tokens": 3000,
            "allow_fallback": True,
            "prompt": "Classify long incident transcript safely",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["requested_model"] == "fast-lite"
    assert body["routed_model"] == "balanced-std"
    assert body["fallback_used"] is True
    assert body["fallback_reason"] == "MAX_TOKENS_EXCEEDED"


@pytest.mark.edge_case
def test_small_max_tokens_bounds_completion_output_cleanly(client: TestClient) -> None:
    res = client.post(
        "/inference/complete",
        json={
            "tenant_id": "acme-fin",
            "task_class": "summarization",
            "max_tokens": 16,
            "prompt": "Summarize long operational compliance policy in one sentence.",
        },
    )
    assert res.status_code == 200
    assert res.json()["usage"]["completion_tokens"] <= 16
