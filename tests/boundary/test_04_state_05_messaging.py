"""Boundary integration tests: 04 State Management + 05 Messaging and Events (B-05)."""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_interrupt_between_state_update_and_ack_recovers_without_duplicate_effect(
    phase_loader, tmp_path: Path
) -> None:
    p4 = phase_loader(
        "04-state-agent-memory",
        {
            "application.main": ["create_state_app"],
            "config.settings": ["load_state_settings"],
        },
    )
    p5 = phase_loader(
        "05-messaging-events",
        {
            "application.main": ["create_messaging_app"],
            "config.settings": ["load_messaging_settings"],
        },
    )

    state_cfg = p4["load_state_settings"](
        env_overrides={
            "STATE_DB_PATH": str(tmp_path / "b05-primary.db"),
            "STATE_STANDBY_DB_PATH": str(tmp_path / "b05-standby.db"),
        }
    )
    msg_cfg = p5["load_messaging_settings"](
        env_overrides={
            "MSG_VISIBILITY_TIMEOUT_SECONDS": "0.05",
            "MSG_MAX_RECEIVE_COUNT": "3",
            "MSG_IDEMPOTENCY_DB_PATH": str(tmp_path / "b05-idem.db"),
        }
    )

    with TestClient(p4["create_state_app"](state_cfg)) as state_client:
        state_updates = 0

        def _update_phase04_state(envelope: Any) -> dict[str, Any]:
            nonlocal state_updates
            state_updates += 1
            res = state_client.put(
                f"/state/{envelope.tenant_id}/{envelope.idempotency_key}",
                headers={"X-Tenant-ID": envelope.tenant_id},
                json={
                    "data": {"processed": True, "payload": envelope.payload},
                    "expected_version": 0,
                },
            )
            assert res.status_code == 200, res.text
            return {"state_version": res.json()["version"]}

        msg_client = TestClient(
            p5["create_messaging_app"](settings=msg_cfg, side_effect_callback=_update_phase04_state)
        )

        # Publish event that crashes right after state update, BEFORE queue DeleteMessage ACK
        pub = msg_client.post(
            "/messages/publish",
            json={
                "tenant_id": "acme-fin",
                "event_type": "state.checkpoint.saved",
                "idempotency_key": "order-ckpt-77",
                "payload": {"amount": 42},
                "simulate_crash_before_ack": True,
            },
        )
        assert pub.status_code == 202

        c1 = msg_client.post("/messages/consume", json={"max_messages": 10}).json()
        assert c1["outcomes"][0]["outcome"] == "CRASHED_BEFORE_ACK"
        assert state_updates == 1
        assert state_client.get("/state/acme-fin/order-ckpt-77").json()["version"] == 1
        assert msg_client.get("/metrics").json()["inflight_depth"] == 1

        # Visibility expires -> redelivered -> idempotent consumer skips duplicate state update
        assert msg_client.post("/queue/expire-visibility").json()["requeued_or_dlq_moved"] == 1
        c2 = msg_client.post("/messages/consume", json={"max_messages": 10}).json()
        assert c2["outcomes"][0]["outcome"] == "DUPLICATE_SKIPPED"

        # State preserved cleanly at version=1 (never applied twice), queue fully drained
        assert state_updates == 1
        final_state = state_client.get("/state/acme-fin/order-ckpt-77").json()
        assert final_state["version"] == 1
        assert final_state["data"]["processed"] is True
        metrics = msg_client.get("/metrics").json()
        assert metrics["ready_depth"] == 0
        assert metrics["inflight_depth"] == 0
        assert metrics["duplicates_prevented"] == 1
