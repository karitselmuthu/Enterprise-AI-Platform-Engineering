"""Integration tests for Gate F closed-loop AI SDLC pipeline across Phases 01-14."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.integration
def test_gate_f_closed_loop_pipeline_and_sre_feedback(sdlc_client: TestClient) -> None:
    assert sdlc_client.get("/health").json()["phase"] == "15-ai-sdlc-integration"
    assert sdlc_client.get("/ready").json()["layers"] == 13

    payload = json.loads((FIXTURES / "valid" / "execute-pipeline.json").read_text(encoding="utf-8"))
    res = sdlc_client.post("/sdlc/pipeline/execute", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert res.headers.get("X-Correlation-Id") == "corr-gate-f-fixture-001"
    assert body["status"] == "COMPLETED"
    assert body["reason_code"] == "GATE_F_COMPLETED"
    assert body["stages_executed"] == ["triage", "architect", "coder", "qa", "release", "sre"]
    assert body["approved_scope"] == ["SHOP-1", "SHOP-2"]
    assert body["repair_needed"] is False
    assert body["corrections_by_code"]
    assert body["eval_passed"] is True
    assert body["release_status"] == "PROMOTED"
    assert body["dr_region"] == "us-east-1"
    assert body["total_cost_usd"] > 0.0

    # Approval gate check when approve_release=false
    paused_payload = {**payload, "approve_release": False, "correlation_id": "corr-gate-f-pause"}
    paused = sdlc_client.post("/sdlc/pipeline/execute", json=paused_payload).json()
    assert paused["status"] == "AWAITING_APPROVAL"
    assert paused["reason_code"] == "RELEASE_APPROVAL_REQUIRED"
    assert paused["release_status"] == "PENDING_APPROVAL"

    # Closed-loop SRE -> Triage feedback check (--sre-review)
    sre_payload = json.loads(
        (FIXTURES / "synthetic" / "sre-review.json").read_text(encoding="utf-8")
    )["incident_review"]
    sre = sdlc_client.post("/sdlc/sre/incident-review", json=sre_payload).json()
    assert sre["readiness_status"] == "Needs detail"
    assert sre["triage_decision"] == "Needs detail first"
    assert sre["in_approved_scope"] is False
    assert sre["event_status"] == "PROCESSED"


@pytest.mark.integration
def test_triage_endpoint_detects_tampered_register(sdlc_client: TestClient) -> None:
    payload = json.loads((FIXTURES / "valid" / "execute-pipeline.json").read_text(encoding="utf-8"))
    tr = sdlc_client.post(
        "/sdlc/triage/run",
        json={
            "tenant_id": payload["tenant_id"],
            "issues": payload["issues"],
            "proposed_rows": payload["proposed_rows"],
        },
    ).json()
    assert tr["status"] == "COMPLETED"
    assert tr["approved_scope"] == ["SHOP-1", "SHOP-2"]

    tampered = sdlc_client.post(
        "/sdlc/triage/run",
        json={
            "tenant_id": payload["tenant_id"],
            "issues": payload["issues"],
            "proposed_rows": payload["proposed_rows"],
            "expected_register_sha256": "deadbeef" * 8,
        },
    ).json()
    assert tampered["status"] == "FAILED"
    assert tampered["reason_code"] == "REGISTER_TAMPERED"
