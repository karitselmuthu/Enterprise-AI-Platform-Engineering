"""Edge-case tests for untrusted issue prompt injection and vague acceptance criteria."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.edge_case
def test_prompt_injection_and_vague_acceptance_blocked(sdlc_client: TestClient) -> None:
    invalid = json.loads((FIXTURES / "invalid" / "blocked-issues.json").read_text(encoding="utf-8"))

    # 1. Prompt injection embedded inside an issue description stops before Architect/Coder
    inj = sdlc_client.post(
        "/sdlc/pipeline/execute",
        json={
            "tenant_id": "acme-fin",
            "issues": [invalid["prompt_injection_issue"]],
            "correlation_id": "corr-gate-f-inj",
        },
    ).json()
    assert inj["status"] == "DENIED"
    assert inj["reason_code"] == "PROMPT_INJECTION_DETECTED"
    assert inj["stages_executed"] == ["triage"]

    # 2. Vague acceptance ('fast', 'user friendly', 'looks good') blocked from approved_scope
    vague = sdlc_client.post(
        "/sdlc/pipeline/execute",
        json={
            "tenant_id": "acme-fin",
            "issues": [invalid["vague_issue"]],
            "proposed_rows": [["1", "OPS-1", "Start now", "CEO asks", "none", "-"]],
            "correlation_id": "corr-gate-f-vague",
        },
    ).json()
    assert vague["status"] == "BLOCKED"
    assert vague["reason_code"] == "NO_APPROVED_SCOPE"
    assert vague["approved_scope"] == []
