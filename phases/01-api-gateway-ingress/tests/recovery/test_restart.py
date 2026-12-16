"""Recovery tests simulating application restart and configuration correction (FI-010)."""

import pytest
from application.main import create_app
from config.settings import ConfigurationError, load_settings
from fastapi.testclient import TestClient
from handlers.authentication import issue_jwt


@pytest.mark.recovery
def test_application_restart_restores_health_and_readiness(make_token) -> None:
    app_v1 = create_app()
    token = make_token()
    with TestClient(app_v1) as c1:
        assert c1.get("/health").status_code == 200
        assert c1.get("/ready").status_code == 200

    # Simulate fresh process startup after restart with corrected configuration
    with pytest.raises(ConfigurationError):
        load_settings(env_overrides={"GATEWAY_BACKEND_TIMEOUT_SECONDS": "-1"})

    corrected_settings = load_settings(env_overrides={"GATEWAY_BACKEND_TIMEOUT_SECONDS": "1.0"})
    app_v2 = create_app(settings=corrected_settings)
    fresh_token = issue_jwt(corrected_settings, "u1", "acme-fin", "analyst", ["requests:submit"])
    with TestClient(app_v2) as c2:
        assert c2.get("/health").status_code == 200
        assert c2.get("/ready").status_code == 200
        resp = c2.post(
            "/api/v1/requests",
            headers={"Authorization": f"Bearer {fresh_token}"},
            json={
                "tenant_id": "acme-fin",
                "actor_id": "u1",
                "category": "knowledge-query",
                "payload": {"question": "post-restart"},
            },
        )
        assert resp.status_code == 202
    assert token != ""
