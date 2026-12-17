"""Security & FinOps guard tests for tenant budget caps and log prompt redaction."""

import json
import logging

import pytest
from application.main import create_inference_app
from config.settings import load_inference_settings
from fastapi.testclient import TestClient


@pytest.mark.security
def test_tenant_budget_exhaustion_returns_402_and_isolates_tenants() -> None:
    cfg = load_inference_settings(env_overrides={"INF_TENANT_BUDGET_USD": "0.00001"})
    with TestClient(create_inference_app(settings=cfg)) as tc:
        first = tc.post(
            "/inference/complete",
            json={
                "tenant_id": "tenant-capped",
                "task_class": "reasoning",
                "prompt": "First request uses full micro-budget",
            },
        )
        assert first.status_code == 200

        blocked = tc.post(
            "/inference/complete",
            json={
                "tenant_id": "tenant-capped",
                "task_class": "classification",
                "prompt": "Second request must be rejected cleanly",
            },
        )
        assert blocked.status_code == 402
        assert blocked.json()["error_code"] == "BUDGET_EXHAUSTED"

        other = tc.post(
            "/inference/complete",
            json={
                "tenant_id": "tenant-fresh",
                "task_class": "classification",
                "prompt": "Independent tenant retains separate budget",
            },
        )
        assert other.status_code == 200


@pytest.mark.security
def test_logs_redact_sensitive_prompt_content(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    secret_phrase = "CONFIDENTIAL_PAYROLL_MARKER_9912"
    with caplog.at_level(logging.INFO):
        res = client.post(
            "/inference/complete",
            json={
                "tenant_id": "acme-fin",
                "task_class": "rag-qa",
                "prompt": f"Summarize {secret_phrase} rules",
            },
        )
        assert res.status_code == 200

    combined_logs = json.dumps([rec.message for rec in caplog.records])
    assert secret_phrase not in combined_logs
