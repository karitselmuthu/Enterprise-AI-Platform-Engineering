"""Security tests for tenant isolation and privacy redaction in memory and logs."""

import io
import logging

import pytest
from fastapi.testclient import TestClient


@pytest.mark.security
def test_tenant_isolation_and_privacy_redaction(client: TestClient) -> None:
    blocked = client.put(
        "/state/acme-fin/secret-key",
        headers={"X-Tenant-ID": "evil-tenant"},
        json={"data": {"ok": False}},
    )
    assert blocked.status_code == 403
    assert blocked.json()["error_code"] == "TENANT_ISOLATION_VIOLATION"

    secret_val = "demo-private-value-999"
    buf = io.StringIO()
    logger = logging.getLogger("04-state-agent-memory")
    capture = logging.StreamHandler(buf)
    logger.addHandler(capture)
    try:
        res = client.put(
            "/memory/acme-fin/sec-sess",
            headers={"X-Tenant-ID": "acme-fin"},
            json={
                "memory_key": "cred-check",
                "content": {"api_key": secret_val, "region": "us-east-1"},
            },
        )
    finally:
        logger.removeHandler(capture)

    assert res.status_code == 200
    assert res.json()["content"]["api_key"] == "[REDACTED]"
    assert res.json()["content"]["region"] == "us-east-1"
    assert secret_val not in buf.getvalue()
