"""Security tests verifying secret redaction in workflow logs and schema strictness."""

import io
import logging

import pytest
from fastapi.testclient import TestClient


@pytest.mark.security
def test_sensitive_payload_fields_redacted_in_logs(client: TestClient) -> None:
    secret_marker = "unit-test-secret-marker-999"
    buf = io.StringIO()
    logger = logging.getLogger("03-workflow-orchestration")
    capture_handler = logging.StreamHandler(buf)
    logger.addHandler(capture_handler)
    try:
        resp = client.post(
            "/executions",
            json={
                "tenant_id": "acme-sec",
                "actor_id": "sec-user",
                "category": "access-request",
                "payload": {
                    "token": secret_marker,
                    "resource": "audit-bucket",
                    "goal": "Call 9876543210 or mail priya@example.com",
                },
            },
        )
    finally:
        logger.removeHandler(capture_handler)

    logged = buf.getvalue()
    assert resp.status_code == 200
    assert "workflow_started" in logged
    assert "[REDACTED]" in logged
    assert secret_marker not in logged
    assert "9876543210" not in logged and "priya@example.com" not in logged
