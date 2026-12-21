"""Integration tests for FinOps attribution, summary rollups, and budgets."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def test_usage_attribution_and_summary_rollup(client: TestClient) -> None:
    assert client.get("/health").json()["status"] == "healthy"
    assert client.get("/ready").json()["status"] == "ready"

    usages = json.loads((FIXTURES / "usage" / "sample-usage.json").read_text("utf-8"))
    for entry in usages:
        resp = client.post("/finops/usage", json=entry)
        assert resp.status_code == 200
        assert resp.headers["x-correlation-id"] == entry["correlation_id"]

    summary = client.get("/finops/summary").json()
    assert summary["record_count"] == 2
    assert "acme-fin" in summary["tenant_spend_usd"]
    assert "balanced-std" in summary["model_spend_usd"]
    assert "fast-lite" in summary["model_spend_usd"]

    records = client.get("/finops/records", params={"correlation_id": "corr-usage-1"}).json()
    assert records["count"] == 1
