"""Integration tests for Phase 08 task routing, usage capture, and RAG abstention."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.integration
def test_task_class_routing_usage_and_catalog(client: TestClient) -> None:
    assert client.get("/").status_code == 200
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/ready").json()["status"] == "ready"
    assert len(client.get("/models").json()) == 3

    lines = (FIXTURES_DIR / "valid" / "requests.jsonl").read_text(encoding="utf-8").splitlines()
    for line in lines:
        case = json.loads(line)
        res = client.post(
            "/inference/complete",
            json={
                "tenant_id": case["tenant_id"],
                "task_class": case["task_class"],
                "prompt": case["prompt"],
            },
        )
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["routed_model"] == case["expected_model"]
        assert body["fallback_used"] is False
        assert body["usage"]["total_tokens"] > 0
        assert body["usage"]["estimated_cost_usd"] > 0

    metrics = client.get("/metrics").json()
    assert metrics["total_requests"] == 3
    assert metrics["total_cost_usd"] > 0


@pytest.mark.integration
def test_rag_no_answer_triggers_zero_cost_abstention(client: TestClient) -> None:
    res = client.post(
        "/inference/complete",
        json={
            "tenant_id": "acme-fin",
            "task_class": "rag-qa",
            "prompt": "Explain internal policy X",
            "rag_answered": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["abstained"] is True
    assert body["abstention_reason"] == "INSUFFICIENT_RAG_CONTEXT"
    assert body["usage"]["total_tokens"] == 0
    assert body["usage"]["estimated_cost_usd"] == 0.0
