"""Evaluation & LLMOps regression gate tests."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def test_evaluation_pass_and_regression_detection(client: TestClient) -> None:
    cases = json.loads((FIXTURES / "evaluations" / "eval-cases.json").read_text("utf-8"))
    for case in cases:
        resp = client.post("/evaluations/run", json=case)
        assert resp.status_code == 200
        body = resp.json()
        assert body["passed"] is case["expected_passed"]
        assert body["regression_detected"] is (not case["expected_passed"])

    metrics = client.get("/metrics").json()
    assert metrics["eval_count"] == 2
    assert metrics["regression_count"] == 1
