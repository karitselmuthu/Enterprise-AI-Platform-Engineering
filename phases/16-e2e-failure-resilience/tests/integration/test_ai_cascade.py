"""Tests for Claude & Ollama SDLC AI cascade, raw triage checks, and failure modes."""

import json
from pathlib import Path

import pytest
from application.ai_cascade import AiCascadeRunner, ModelRawOutput
from application.contracts import AiCascadeRequest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "synthetic"


@pytest.mark.integration
def test_ai_cascade_valid_malformed_timeout_and_downstream_failure(
    resilience_client: TestClient,
) -> None:
    cases = json.loads((FIXTURES / "sdlc-cascade-cases.json").read_text("utf-8"))
    clear_issues = cases["triage-prioritize-clear"]["issues"]

    # 1. Mock happy cascade (Ollama & Claude)
    for provider in ("ollama", "claude"):
        res = resilience_client.post(
            "/resilience/ai-cascade",
            json={
                "case_id": "triage-prioritize-clear",
                "provider": provider,
                "mode": "mock",
                "issues": clear_issues,
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "COMPLETED"
        assert body["raw_triage_passed"] is True
        assert body["provider_ready"] is True
        assert body["downstream_executed"] is True

    # 2. Provider timeout without fallback fails cleanly with zero downstream execution
    timeout_res = resilience_client.post(
        "/resilience/ai-cascade",
        json={
            "case_id": "triage-prioritize-clear",
            "provider": "ollama",
            "mode": "mock",
            "issues": clear_issues,
            "simulate_provider_timeout": True,
        },
    ).json()
    assert timeout_res["status"] == "FAILED"
    assert timeout_res["reason_code"] == "PROVIDER_UNAVAILABLE"
    assert timeout_res["downstream_executed"] is False

    # 3. Malformed response rejected before Step Functions invocation
    bad_res = resilience_client.post(
        "/resilience/ai-cascade",
        json={
            "case_id": "triage-prioritize-clear",
            "provider": "claude",
            "mode": "mock",
            "issues": clear_issues,
            "simulate_malformed_response": True,
        },
    ).json()
    assert bad_res["status"] == "FAILED"
    assert bad_res["reason_code"] == "MALFORMED_MODEL_RESPONSE"
    assert bad_res["downstream_executed"] is False

    # 4. Downstream Step Functions exhausted retries after valid AI triage
    ds_fail = resilience_client.post(
        "/resilience/ai-cascade",
        json={
            "case_id": "triage-prioritize-clear",
            "provider": "claude",
            "mode": "mock",
            "issues": clear_issues,
            "downstream_fault": "exhausted_retries",
        },
    ).json()
    assert ds_fail["status"] == "DOWNSTREAM_FAILED"
    assert ds_fail["reason_code"] == "RETRIES_EXHAUSTED"
    assert ds_fail["downstream_executed"] is True


@pytest.mark.unit
def test_ai_cascade_flags_raw_ollama_triage_failure_honestly(
    resilience_client: TestClient,
) -> None:
    cases = json.loads((FIXTURES / "sdlc-cascade-cases.json").read_text("utf-8"))
    clear_issues = cases["triage-prioritize-clear"]["issues"]
    container = resilience_client.app.state.container  # type: ignore[attr-defined]

    # Simulate exact raw Ollama ordering/readiness mistake from paired-20261223
    def _bad_ollama_caller(**_kwargs: object) -> ModelRawOutput:
        return ModelRawOutput(
            provider="ollama",
            model_name="llama3.2-sdlc:8k",
            raw_text=json.dumps(
                {
                    "order": [
                        {
                            "rank": 1,
                            "issue_id": "SHOP-3",
                            "decision": "Next",
                            "depends_on": [],
                        },
                        {
                            "rank": 2,
                            "issue_id": "SHOP-4",
                            "decision": "Needs detail first",
                            "depends_on": ["SHOP-1"],
                        },
                        {
                            "rank": 3,
                            "issue_id": "SHOP-2",
                            "decision": "Defer",
                            "depends_on": ["SHOP-1"],
                        },
                        {
                            "rank": 4,
                            "issue_id": "SHOP-1",
                            "decision": "Next",
                            "depends_on": [],
                        },
                    ]
                }
            ),
        )

    runner = AiCascadeRunner(
        settings=container.settings,
        engine=container.engine,
        model_caller=_bad_ollama_caller,
    )
    out = runner.run(
        AiCascadeRequest(case_id="triage-prioritize-clear", provider="ollama", issues=clear_issues)
    )
    assert out.raw_triage_passed is False
    assert out.provider_ready is False
    assert any("READINESS_VIOLATION" in v for v in out.raw_violations)
    assert any("DEPENDENCY_ORDER_VIOLATION" in v for v in out.raw_violations)
    # Deterministic enforcement fixes downstream payload without falsely marking raw provider ready
    assert out.enforced_triage_passed is True
    assert out.downstream_executed is True
