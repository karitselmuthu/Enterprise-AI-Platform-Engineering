"""Boundary integration tests: 08-11 + 13 FinOps and Cost Optimization (B-12)."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_model_and_agent_usage_attributed_to_tenant_and_budget_evaluated(phase_loader) -> None:
    p8 = phase_loader(
        "08-model-inference-routing",
        {
            "application.main": ["create_inference_app"],
            "config.settings": ["load_inference_settings"],
        },
    )
    p9 = phase_loader(
        "09-agent-runtime-tools",
        {
            "application.main": ["create_agent_app"],
            "config.settings": ["load_agent_settings"],
        },
    )
    p13 = phase_loader(
        "13-finops",
        {
            "application.main": ["create_finops_app"],
            "config.settings": ["load_finops_settings"],
        },
    )

    inf_app = p8["create_inference_app"](settings=p8["load_inference_settings"]())
    agent_app = p9["create_agent_app"](settings=p9["load_agent_settings"]())
    fin_app = p13["create_finops_app"](settings=p13["load_finops_settings"]())

    with (
        TestClient(inf_app) as inf_client,
        TestClient(agent_app) as agent_client,
        TestClient(fin_app) as fin_client,
    ):
        inf_res = inf_client.post(
            "/inference/complete",
            json={
                "tenant_id": "acme-fin",
                "task_class": "reasoning",
                "prompt": "Compare SLA mitigation cost profiles across regions.",
                "allow_fallback": True,
            },
        ).json()
        usage = inf_res["usage"]

        agent_res = agent_client.post(
            "/agent/runs",
            json={"tenant_id": "acme-fin", "goal": "Check ticket INC-1042 and compute SLA credit."},
        ).json()
        assert agent_res["status"] == "COMPLETED"

        # Attribute model + agent runtime usage into Phase 13 FinOps ledger
        cost_rec = fin_client.post(
            "/finops/usage",
            json={
                "correlation_id": "corr-b12-ai",
                "tenant_id": "acme-fin",
                "workload": "agent-reasoning",
                "environment": "local",
                "model_id": inf_res["routed_model"],
                "input_tokens": usage["prompt_tokens"],
                "output_tokens": usage["completion_tokens"],
                "compute_seconds": 0.5 * agent_res["tool_calls_executed"],
            },
        ).json()
        assert cost_rec["total_cost_usd"] > 0
        summary = fin_client.get("/finops/summary").json()
        assert summary["tenant_spend_usd"]["acme-fin"] == cost_rec["total_cost_usd"]
        assert inf_res["routed_model"] in summary["model_spend_usd"]
