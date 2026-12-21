"""Negative validation tests for unknown prompt versions and empty fields."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def test_unregistered_prompt_version_and_blank_registration_rejected(client: TestClient) -> None:
    bad_evals = json.loads((FIXTURES / "invalid" / "bad-evals.json").read_text("utf-8"))
    resp = client.post("/evaluations/run", json=bad_evals[0])
    assert resp.status_code == 400
    assert resp.json()["detail"]["error_code"] == "UNKNOWN_PROMPT_VERSION"

    blank_prompt = client.post("/prompts/register", json={"version": "   "})
    assert blank_prompt.status_code == 400
    assert blank_prompt.json()["detail"]["error_code"] == "INVALID_PROMPT_VERSION"
