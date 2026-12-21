"""Gate D integration test: Platform-wide controls (01 ingress -> 08 -> 10 -> 11 -> 12 -> 13)."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_gate_d_platform_wide_tracing_eval_recovery_and_cost_attribution(phase_loader) -> None:
    p1 = phase_loader(
        "01-api-gateway-ingress",
        {
            "application.main": ["create_app"],
            "config.settings": ["load_settings"],
            "handlers.authentication": ["issue_jwt"],
        },
    )
    p8 = phase_loader(
        "08-model-inference-routing",
        {
            "application.main": ["create_inference_app"],
            "config.settings": ["load_inference_settings"],
        },
    )
    p10 = phase_loader(
        "10-security-governance",
        {
            "application.main": ["create_security_app"],
            "config.settings": ["load_security_settings"],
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
    p13 = phase_loader(
        "13-finops",
        {
            "application.main": ["create_finops_app"],
            "config.settings": ["load_finops_settings"],
        },
    )

    gw_settings = p1["load_settings"]()
    gw_app = p1["create_app"](settings=gw_settings)
    inf_app = p8["create_inference_app"](settings=p8["load_inference_settings"]())
    sec_app = p10["create_security_app"](settings=p10["load_security_settings"]())
    obs_app = p11["create_observability_app"](settings=p11["load_observability_settings"]())
    dr_app = p12["create_reliability_app"](settings=p12["load_reliability_settings"]())
    fin_app = p13["create_finops_app"](settings=p13["load_finops_settings"]())

    token = p1["issue_jwt"](
        gw_settings,
        subject="gate-d-analyst",
        tenant_id="acme-fin",
        role="analyst",
        scopes=["requests:submit", "requests:validate"],
    )
    corr_id = "corr-gate-d-platform-01"

    with (
        TestClient(gw_app) as gw_client,
        TestClient(inf_app) as inf_client,
        TestClient(sec_app) as sec_client,
        TestClient(obs_app) as obs_client,
        TestClient(dr_app) as dr_client,
        TestClient(fin_app) as fin_client,
    ):
        # 1. Phase 01 ingress authorization & correlation echo
        gw_resp = gw_client.post(
            "/api/v1/requests/validate",
            headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": corr_id},
            json={
                "tenant_id": "acme-fin",
                "actor_id": "gate-d-analyst",
                "category": "knowledge-query",
                "payload": {"question": "Summarize SLA posture"},
            },
        )
        assert gw_resp.status_code == 200
        assert gw_resp.headers["x-correlation-id"] == corr_id

        # 2. Phase 10 security guardrails & Phase 08 inference
        sec_ok = sec_client.post(
            "/policies/evaluate",
            json={
                "tenant_id": "acme-fin",
                "actor_id": "gate-d-analyst",
                "role": "analyst",
                "action": "invoke_tool",
                "tool_name": "lookup_ticket",
                "data_classification": "internal",
                "prompt_text": "Summarize SLA posture",
                "correlation_id": corr_id,
            },
        ).json()
        assert sec_ok["allowed"] is True

        inf_res = inf_client.post(
            "/inference/complete",
            json={
                "tenant_id": "acme-fin",
                "task_class": "rag-qa",
                "prompt": "Summarize SLA posture cleanly.",
                "allow_fallback": True,
            },
        ).json()

        # 3. Phase 11 correlated trace & quality evaluation
        obs_client.post(
            "/telemetry/traces",
            json={
                "correlation_id": corr_id,
                "layer": "08-model-inference-routing",
                "operation": "inference.complete",
                "status": "OK",
                "latency_ms": 18.0,
                "prompt_version": "prompt-v1.2",
                "model_id": inf_res["routed_model"],
                "attributes": {"authorization": f"Bearer {token}"},
            },
        )
        eval_res = obs_client.post(
            "/evaluations/run",
            json={
                "correlation_id": corr_id,
                "prompt_version": "prompt-v1.2",
                "answer_text": "Platform SLA posture meets target objectives cleanly.",
                "grounded": True,
                "latency_ms": 18.0,
                "status": "OK",
            },
        ).json()
        assert eval_res["passed"] is True
        traces = obs_client.get("/telemetry/traces", params={"correlation_id": corr_id}).json()
        assert traces["count"] == 1
        assert traces["traces"][0]["attributes"]["authorization"] == "[REDACTED]"

        # 4. Phase 12 DR snapshot, failover & recovery within RTO
        snap = dr_client.post(
            "/dr/snapshots",
            json={"workload_id": "platform-core", "state": {"last_corr": corr_id}},
        ).json()
        dr_client.post("/dr/probe", json={"region": "primary", "healthy": False})
        dr_client.post("/dr/probe", json={"region": "primary", "healthy": False})
        rec = dr_client.post(
            "/dr/recover",
            json={"snapshot_id": snap["snapshot_id"], "restore_primary_health": True},
        ).json()
        assert rec["recovered"] is True and rec["rto_met"] is True

        # 5. Phase 13 FinOps cost attribution & budget check
        usage = inf_res["usage"]
        cost = fin_client.post(
            "/finops/usage",
            json={
                "correlation_id": corr_id,
                "tenant_id": "acme-fin",
                "workload": "platform-sla",
                "environment": "local",
                "model_id": inf_res["routed_model"],
                "input_tokens": usage["prompt_tokens"],
                "output_tokens": usage["completion_tokens"],
                "compute_seconds": 0.5,
            },
        ).json()
        assert cost["total_cost_usd"] > 0
        assert fin_client.get("/finops/budgets/acme-fin").json()["status"] == "OK"
