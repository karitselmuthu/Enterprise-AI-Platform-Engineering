"""Security tests verifying sensitive payload redaction in publisher/consumer logs."""

import io
import logging

import pytest
from fastapi.testclient import TestClient


@pytest.mark.security
def test_sensitive_payload_fields_redacted_in_messaging_logs(client: TestClient) -> None:
    secret_marker = "msg-test-secret-marker-888"
    buf = io.StringIO()
    logger = logging.getLogger("05-messaging-events")
    capture = logging.StreamHandler(buf)
    logger.addHandler(capture)
    try:
        res = client.post(
            "/messages/publish",
            json={
                "tenant_id": "acme-sec",
                "event_type": "service.requested",
                "idempotency_key": "sec-msg-1",
                "payload": {"password": secret_marker, "action": "reset"},
            },
        )
    finally:
        logger.removeHandler(capture)

    logged = buf.getvalue()
    assert res.status_code == 202
    assert "[REDACTED]" in logged
    assert secret_marker not in logged
