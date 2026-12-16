"""Failover tests verifying routing to alternate healthy backend when primary fails."""

import pytest
from application.main import create_app
from application.mock_backend import MockBackend
from config.settings import load_settings
from fastapi.testclient import TestClient
from handlers.authentication import issue_jwt


@pytest.mark.failover
def test_alternate_backend_failover_succeeds_when_primary_down() -> None:
    settings = load_settings(env_overrides={"GATEWAY_FAILOVER_ENABLED": "true"})
    primary = MockBackend(name="primary-backend", available=False)
    alternate = MockBackend(name="alternate-backend", available=True)
    app = create_app(settings=settings, primary_backend=primary, alternate_backend=alternate)
    token = issue_jwt(settings, "u1", "acme-fin", "analyst", ["requests:submit"])

    with TestClient(app) as client:
        assert client.get("/ready").status_code == 200
        resp = client.post(
            "/api/v1/requests",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "tenant_id": "acme-fin",
                "actor_id": "u1",
                "category": "knowledge-query",
                "payload": {"question": "failover"},
            },
        )
    assert resp.status_code == 202
    body = resp.json()
    assert body["data"]["backend"] == "alternate-backend"
    assert body["data"]["failover_used"] is True
    assert primary.calls == 0
    assert alternate.calls == 1
