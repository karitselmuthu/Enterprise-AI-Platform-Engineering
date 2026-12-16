"""Failure injection tests for auth outage (FI-003), bad config (FI-011), and log fault (FI-012)."""

import pytest
from application.main import create_app
from config.settings import ConfigurationError, load_settings
from fastapi.testclient import TestClient
from middleware.logging import GatewayLogger


@pytest.mark.failure_injection
def test_fi003_auth_provider_unavailable_denies_safely(gateway_app, make_token) -> None:
    gateway_app.state.container.authenticator.provider_available = False
    token = make_token()
    with TestClient(gateway_app) as client:
        resp = client.post(
            "/api/v1/requests",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "tenant_id": "acme-fin",
                "actor_id": "analyst-01",
                "category": "knowledge-query",
                "payload": {"question": "test"},
            },
        )
    assert resp.status_code == 503
    assert resp.json()["error_code"] == "AUTH_PROVIDER_UNAVAILABLE"
    assert gateway_app.state.container.primary_backend.calls == 0


@pytest.mark.failure_injection
def test_fi011_invalid_configuration_fails_startup_safely() -> None:
    with pytest.raises(ConfigurationError):
        load_settings(env_overrides={"GATEWAY_RATE_LIMIT_REQUESTS": "0"})
    with pytest.raises(ConfigurationError):
        load_settings(env_overrides={"GATEWAY_JWT_SECRET": "too-short"})


@pytest.mark.failure_injection
def test_fi012_logging_sink_failure_follows_fail_open_policy(gateway_settings, make_token) -> None:
    def failing_sink(_line: str) -> None:
        raise RuntimeError("log collector down")

    broken_logger = GatewayLogger(fail_open=True, sink=failing_sink)
    app = create_app(settings=gateway_settings, logger=broken_logger)
    token = make_token()

    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/requests",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "tenant_id": "acme-fin",
                "actor_id": "analyst-01",
                "category": "knowledge-query",
                "payload": {"question": "still works"},
            },
        )
    assert resp.status_code == 202
    assert broken_logger.logging_errors >= 1
