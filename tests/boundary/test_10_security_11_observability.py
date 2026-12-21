"""Boundary integration tests: 10 Security & Governance + 11 Observability & AgentOps (B-10)."""

import json

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_allowed_and_denied_security_events_traced_without_leaking_secrets(phase_loader) -> None:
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

    sec_app = p10["create_security_app"](settings=p10["load_security_settings"]())
    obs_app = p11["create_observability_app"](settings=p11["load_observability_settings"]())

    with TestClient(sec_app) as sec_client, TestClient(obs_app) as obs_client:
        corr_allow = "corr-b10-allow"
        allow_resp = sec_client.post(
            "/policies/evaluate",
            json={
                "tenant_id": "acme-fin",
                "actor_id": "analyst-01",
                "role": "analyst",
                "action": "invoke_tool",
                "tool_name": "lookup_ticket",
                "data_classification": "internal",
                "correlation_id": corr_allow,
            },
        ).json()
        assert allow_resp["allowed"] is True

        obs_client.post(
            "/telemetry/traces",
            json={
                "correlation_id": corr_allow,
                "layer": "10-security-governance",
                "operation": "policies.evaluate",
                "status": "OK",
                "latency_ms": allow_resp["latency_ms"],
                "prompt_version": "prompt-v1.2",
                "attributes": {
                    "decision_id": allow_resp["decision_id"],
                    "reason_code": allow_resp["reason_code"],
                    "authorization": "Bearer top-secret-should-redact",
                },
            },
        )

        corr_deny = "corr-b10-deny"
        deny_resp = sec_client.post(
            "/policies/evaluate",
            json={
                "tenant_id": "acme-fin",
                "actor_id": "analyst-01",
                "role": "analyst",
                "action": "invoke_tool",
                "tool_name": "scale_service_replicas",
                "data_classification": "internal",
                "correlation_id": corr_deny,
            },
        ).json()
        assert deny_resp["allowed"] is False

        obs_client.post(
            "/telemetry/traces",
            json={
                "correlation_id": corr_deny,
                "layer": "10-security-governance",
                "operation": "policies.evaluate",
                "status": "DENIED",
                "latency_ms": deny_resp["latency_ms"],
                "prompt_version": "prompt-v1.2",
                "attributes": {
                    "decision_id": deny_resp["decision_id"],
                    "reason_code": deny_resp["reason_code"],
                },
            },
        )

        allow_traces = obs_client.get(
            "/telemetry/traces", params={"correlation_id": corr_allow}
        ).json()
        deny_traces = obs_client.get(
            "/telemetry/traces", params={"correlation_id": corr_deny}
        ).json()
        assert allow_traces["count"] == 1
        assert deny_traces["count"] == 1
        assert deny_traces["traces"][0]["status"] == "DENIED"
        assert "top-secret-should-redact" not in json.dumps(allow_traces)
