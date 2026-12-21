"""Negative validation tests for missing cost tags and unknown models."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def test_missing_tags_and_unknown_model_rejected(client: TestClient) -> None:
    bad_tag = json.loads((FIXTURES / "invalid" / "missing-tags.json").read_text("utf-8"))
    r1 = client.post("/finops/usage", json=bad_tag)
    assert r1.status_code == 422
    assert r1.json()["detail"]["error_code"] == "MISSING_COST_TAGS"

    r2 = client.post(
        "/finops/usage",
        json={
            "correlation_id": "corr-unknown-model",
            "tenant_id": "acme-fin",
            "workload": "qa",
            "environment": "local",
            "model_id": "unpriced-model-x",
            "input_tokens": 100,
            "output_tokens": 100,
        },
    )
    assert r2.status_code == 400
    assert r2.json()["detail"]["error_code"] == "UNKNOWN_MODEL_RATE"
