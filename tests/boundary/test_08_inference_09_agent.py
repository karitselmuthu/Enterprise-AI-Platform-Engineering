"""Boundary integration tests: 08 Model Inference + 09 Agent Runtime & Tools (B-08)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_agent_uses_inference_router_executes_tool_and_handles_model_outage(
    phase_loader,
) -> None:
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
            "application.models": ["PlannedAction"],
            "config.settings": ["load_agent_settings"],
            "handlers.planner": ["PlannerError"],
        },
    )

    inf_app = p8["create_inference_app"](settings=p8["load_inference_settings"]())
    with TestClient(inf_app) as inf_client:
        routed_models: list[str] = []

        def _phase08_planner(plan_ctx: Any) -> Any:
            prompt = f"Step {plan_ctx.step_index} for goal: {plan_ctx.goal}"
            inf_resp = inf_client.post(
                "/inference/complete",
                json={
                    "tenant_id": plan_ctx.tenant_id,
                    "task_class": "reasoning",
                    "prompt": prompt,
                    "allow_fallback": True,
                },
            )
            if inf_resp.status_code >= 500:
                body = inf_resp.json()
                raise p9["PlannerError"](
                    inf_resp.status_code, body["error_code"], body["message"]
                )
            body = inf_resp.json()
            routed_models.append(body["routed_model"])

            if plan_ctx.step_index == 0:
                return p9["PlannedAction"](
                    action_type="CALL_TOOL",
                    tool_name="lookup_ticket",
                    args={"ticket_id": "INC-1042"},
                )
            return p9["PlannedAction"](
                action_type="FINAL_ANSWER",
                answer_text=f"{body['output_text']} | tool={plan_ctx.trace[-1].observation}",
            )

        agent_app = p9["create_agent_app"](
            settings=p9["load_agent_settings"](),
            planner_fn=_phase08_planner,
        )
        with TestClient(agent_app) as agent_client:
            # 1. Normal path: Phase 08 uses reasoning-pro -> Phase 09 executes lookup_ticket
            ok = agent_client.post(
                "/agent/runs",
                json={"tenant_id": "acme-fin", "goal": "Inspect ticket INC-1042 via LLM planner"},
            )
            assert ok.status_code == 200
            assert ok.json()["status"] == "COMPLETED"
            assert ok.json()["tool_calls_executed"] == 1
            assert routed_models == ["reasoning-pro", "reasoning-pro"]

            # 2. Primary model unavailable -> Phase 08 falls back to balanced-std -> agent succeeds
            inf_client.post(
                "/providers/toggle",
                json={"model_id": "reasoning-pro", "fault_mode": "unavailable"},
            )
            routed_models.clear()
            fb = agent_client.post(
                "/agent/runs",
                json={"tenant_id": "acme-fin", "goal": "Inspect ticket INC-1042 during outage"},
            )
            assert fb.status_code == 200
            assert fb.json()["status"] == "COMPLETED"
            assert fb.json()["tool_calls_executed"] == 1
            assert routed_models == ["balanced-std", "balanced-std"]

            # 3. All Phase 08 models unavailable -> Agent surfaces controlled 503 outage
            for mid in ("balanced-std", "fast-lite"):
                inf_client.post(
                    "/providers/toggle",
                    json={"model_id": mid, "fault_mode": "unavailable"},
                )
            down = agent_client.post(
                "/agent/runs",
                json={"tenant_id": "acme-fin", "goal": "Inspect ticket INC-1042 when models down"},
            )
            assert down.status_code == 503
            assert down.json()["error_code"] == "PROVIDER_UNAVAILABLE"
