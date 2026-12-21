"""Boundary integration tests: 01-11 + 12 Reliability and Disaster Recovery (B-11)."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_dependency_outage_triggers_failover_and_verified_recovery(phase_loader) -> None:
    p8 = phase_loader(
        "08-model-inference-routing",
        {
            "application.main": ["create_inference_app"],
            "config.settings": ["load_inference_settings"],
        },
    )
    p11 = phase_loader(
        "11-observability-agentops",
        {
            "application.main": ["create_observability_app"],
            "config.settings": ["load_observability_settings"],
        },
    )
    p12 = phase_loader(
        "12-reliability-disaster-recovery",
        {
            "application.main": ["create_reliability_app"],
            "config.settings": ["load_reliability_settings"],
        },
    )

    inf_app = p8["create_inference_app"](settings=p8["load_inference_settings"]())
    obs_app = p11["create_observability_app"](settings=p11["load_observability_settings"]())
    dr_app = p12["create_reliability_app"](settings=p12["load_reliability_settings"]())

    with (
        TestClient(inf_app) as inf_client,
        TestClient(obs_app) as obs_client,
        TestClient(dr_app) as dr_client,
    ):
        snap = dr_client.post(
            "/dr/snapshots",
            json={"workload_id": "ai-path", "state": {"primary_model": "reasoning-pro"}},
        ).json()

        # Fail primary inference model -> fallback serves, while DR shifts to secondary
        inf_client.post(
            "/providers/toggle", json={"model_id": "reasoning-pro", "fault_mode": "unavailable"}
        )
        dr_client.post("/dr/probe", json={"region": "primary", "healthy": False})
        fail_state = dr_client.post(
            "/dr/probe", json={"region": "primary", "healthy": False}
        ).json()
        assert fail_state["failover_active"] is True
        assert fail_state["active_region"] == "us-west-2"

        fb = inf_client.post(
            "/inference/complete",
            json={
                "tenant_id": "acme-fin",
                "task_class": "reasoning",
                "prompt": "Confirm failover availability.",
                "allow_fallback": True,
            },
        ).json()
        assert fb["routed_model"] == "balanced-std"

        # Restore primary inference model + fail back primary region in Phase 12
        inf_client.post(
            "/providers/toggle", json={"model_id": "reasoning-pro", "fault_mode": "healthy"}
        )
        rec = dr_client.post(
            "/dr/recover",
            json={"snapshot_id": snap["snapshot_id"], "restore_primary_health": True},
        ).json()
        assert rec["recovered"] is True
        assert rec["rto_met"] is True
        assert rec["active_region"] == "us-east-1"

        obs_client.post(
            "/telemetry/traces",
            json={
                "correlation_id": "corr-b11-dr",
                "layer": "12-reliability-disaster-recovery",
                "operation": "dr.recover",
                "status": "OK",
                "latency_ms": rec["rto_ms"],
                "prompt_version": "prompt-v1.2",
                "attributes": {"restored_region": rec["active_region"]},
            },
        )
        assert (
            obs_client.get("/telemetry/traces", params={"correlation_id": "corr-b11-dr"}).json()[
                "count"
            ]
            == 1
        )
