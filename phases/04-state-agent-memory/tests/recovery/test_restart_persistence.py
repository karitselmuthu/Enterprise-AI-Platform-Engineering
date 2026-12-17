"""Recovery tests verifying durable state survives full app restart."""

import pytest
from application.main import create_state_app
from config.settings import StateSettings
from fastapi.testclient import TestClient


@pytest.mark.recovery
def test_durable_state_and_memory_survive_app_restart(
    state_settings: StateSettings,
) -> None:
    app1 = create_state_app(state_settings)
    with TestClient(app1) as c1:
        assert (
            c1.put(
                "/state/acme-fin/restart-ckpt",
                json={"data": {"status": "PAUSED", "next_step_index": 2}, "expected_version": 0},
            ).status_code
            == 200
        )
        assert (
            c1.put(
                "/memory/acme-fin/sess-restart",
                json={"memory_key": "context", "content": {"goal": "resume-safely"}},
            ).status_code
            == 200
        )

    # Fresh FastAPI container pointed at same SQLite WAL files
    app2 = create_state_app(state_settings)
    with TestClient(app2) as c2:
        restored = c2.get("/state/acme-fin/restart-ckpt")
        assert restored.status_code == 200
        assert restored.json()["data"]["next_step_index"] == 2
        assert restored.json()["version"] == 1

        mem = c2.get("/memory/acme-fin/sess-restart")
        assert mem.status_code == 200
        assert mem.json()[0]["content"]["goal"] == "resume-safely"
