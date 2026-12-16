"""Failure injection test for backend timeout (FI-002)."""

import pytest
from application.main import create_app
from application.mock_backend import MockBackend
from config.settings import load_settings
from fastapi.testclient import TestClient
from handlers.authentication import issue_jwt


@pytest.mark.failure_injection
def test_fi002_backend_timeout_returns_504() -> None:
    settings = load_settings(env_overrides={"GATEWAY_BACKEND_TIMEOUT_SECONDS": "0.02"})
    slow_backend = MockBackend(available=True, artificial_delay_seconds=0.2)
    app = create_app(settings=settings, primary_backend=slow_backend)
    token = issue_jwt(settings, "u1", "acme-fin", "analyst", ["requests:submit"])

    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/requests",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "tenant_id": "acme-fin",
                "actor_id": "u1",
                "category": "knowledge-query",
                "payload": {"question": "slow"},
            },
        )
    assert resp.status_code == 504
    body = resp.json()
    assert body["error_code"] == "BACKEND_TIMEOUT"
    assert body["retryable"] is True
    assert slow_backend.calls == 0
