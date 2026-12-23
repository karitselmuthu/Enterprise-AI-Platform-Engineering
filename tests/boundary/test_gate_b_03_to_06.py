"""Gate B integration test: 03 Orchestration + 04 State + 05 Messaging + 06 Caching."""

from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_gate_b_workflow_state_messaging_and_cache_consistency(
    phase_loader, tmp_path: Path
) -> None:
    p3 = phase_loader(
        "03-workflow-orchestration",
        {
            "application.router": ["create_workflow_router"],
            "config.settings": ["load_workflow_settings"],
            "handlers.orchestrator": ["WorkflowOrchestrator"],
            "handlers.state_store": ["ExecutionStore"],
            "handlers.task_handlers": ["TaskHandlerRegistry"],
        },
    )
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
    p6 = phase_loader(
        "06-caching-performance",
        {
            "application.main": ["create_cache_app"],
            "config.settings": ["load_cache_settings"],
        },
    )

    state_cfg = p4["load_state_settings"](
        env_overrides={
            "STATE_DB_PATH": str(tmp_path / "gateb-primary.db"),
            "STATE_STANDBY_DB_PATH": str(tmp_path / "gateb-standby.db"),
        }
    )
    msg_cfg = p5["load_messaging_settings"](
        env_overrides={
            "MSG_MAX_RECEIVE_COUNT": "3",
            "MSG_IDEMPOTENCY_DB_PATH": str(tmp_path / "gateb-idem.db"),
        }
    )
    cache_cfg = p6["load_cache_settings"](env_overrides={"CACHE_ORIGIN_DELAY_MS": "2.0"})
    wf_settings = p3["load_workflow_settings"](
        env_overrides={"WORKFLOW_RETRY_DELAY_SECONDS": "0.0"}
    )

    with TestClient(p4["create_state_app"](state_cfg)) as state_client:
        # Initial policy v1 stored in Phase 04 and warmed in Phase 06 cache
        assert (
            state_client.put(
                "/state/acme-fin/sla-tier-gold",
                headers={"X-Tenant-ID": "acme-fin"},
                json={"data": {"tier": "gold-v1"}, "expected_version": 0},
            ).status_code
            == 200
        )

        def _origin_reader(tenant_id: str, namespace: str, resource_key: str) -> dict[str, Any]:
            del namespace
            resp = state_client.get(
                f"/state/{tenant_id}/{resource_key}",
                headers={"X-Tenant-ID": tenant_id},
            )
            assert resp.status_code == 200
            return resp.json()

        with TestClient(
            p6["create_cache_app"](settings=cache_cfg, origin_reader=_origin_reader)
        ) as cache_client:
            cache_read = {
                "tenant_id": "acme-fin",
                "namespace": "policy",
                "resource_key": "sla-tier-gold",
            }
            first_read = cache_client.post("/workload/read", json=cache_read).json()
            assert first_read["origin_version"] == 1
            assert cache_client.post("/workload/read", json=cache_read).json()["cache_hit"] is True

            side_effect_runs = 0

            def _apply_policy_and_invalidate(envelope: Any) -> dict[str, Any]:
                nonlocal side_effect_runs
                side_effect_runs += 1
                res = state_client.put(
                    f"/state/{envelope.tenant_id}/sla-tier-gold",
                    headers={"X-Tenant-ID": envelope.tenant_id},
                    json={"data": envelope.payload, "expected_version": 1},
                )
                assert res.status_code == 200, res.text
                inv = cache_client.post("/cache/invalidate", json=cache_read)
                assert inv.status_code == 200
                return {"new_version": res.json()["version"]}

            msg_client = TestClient(
                p5["create_messaging_app"](
                    settings=msg_cfg, side_effect_callback=_apply_policy_and_invalidate
                )
            )

            wf_store = p3["ExecutionStore"](
                max_active_executions=wf_settings.max_active_executions
            )

            def _orchestrate_policy_update(stored: Any, timeout_seconds: float) -> dict[str, Any]:
                del timeout_seconds
                exec_id = stored.detail.execution_id
                pub = msg_client.post(
                    "/messages/publish",
                    json={
                        "tenant_id": stored.request.tenant_id,
                        "event_type": "state.checkpoint.saved",
                        "idempotency_key": f"gateb-{exec_id}",
                        "payload": {"tier": "gold-v2"},
                        "duplicate_count": 2,
                    },
                )
                assert pub.status_code == 202
                msg_client.post("/messages/consume", json={"max_messages": 10})
                dup_count = msg_client.get("/metrics").json()["duplicates_prevented"]
                return {
                    "processed": True,
                    "processor": "gate-b-messaging-state-cache",
                    "failover_used": False,
                    "duplicates_prevented": dup_count,
                    "summary": f"Updated policy and invalidated cache for {exec_id}",
                }

            handlers = p3["TaskHandlerRegistry"](
                failover_enabled=wf_settings.failover_enabled,
                process_executor=_orchestrate_policy_update,
            )
            orch = p3["WorkflowOrchestrator"](wf_settings, wf_store, handlers)
            wf_app = FastAPI()
            wf_app.include_router(
                p3["create_workflow_router"](wf_settings, wf_store, handlers, orch)
            )
            wf_client = TestClient(wf_app)

            wf_res = wf_client.post(
                "/executions",
                json={
                    "tenant_id": "acme-fin",
                    "actor_id": "gate-b-operator",
                    "category": "deployment-approval",
                    "payload": {"tier": "gold-v2"},
                },
            )
            assert wf_res.status_code == 200
            assert wf_res.json()["status"] == "SUCCEEDED"
            assert side_effect_runs == 1
            assert msg_client.get("/metrics").json()["duplicates_prevented"] == 1

            # Cache reflects v2 cleanly from Phase 04 state
            refreshed = cache_client.post("/workload/read", json=cache_read).json()
            assert refreshed["cache_hit"] is False
            assert refreshed["origin_version"] == 2
            assert refreshed["value"]["tier"] == "gold-v2"
