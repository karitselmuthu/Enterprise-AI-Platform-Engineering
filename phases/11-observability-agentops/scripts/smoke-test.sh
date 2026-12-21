#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"

export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
from fastapi.testclient import TestClient
from application.main import create_observability_app

with TestClient(create_observability_app()) as client:
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200

    tr = client.post(
        "/telemetry/traces",
        json={
            "correlation_id": "corr-p11-smoke",
            "layer": "10-security-governance",
            "operation": "policies.evaluate",
            "status": "OK",
            "latency_ms": 3.5,
            "prompt_version": "prompt-v1.2",
            "attributes": {"token": "sensitive-value", "email": "alice@example.com"},
        },
    )
    assert tr.status_code == 200
    assert tr.json()["attributes"]["token"] == "[REDACTED]"

    ev_ok = client.post(
        "/evaluations/run",
        json={
            "correlation_id": "corr-p11-smoke",
            "prompt_version": "prompt-v1.2",
            "answer_text": "Verified SLA status cleanly against enterprise policy.",
            "grounded": True,
            "latency_ms": 30.0,
            "status": "OK",
        },
    )
    assert ev_ok.status_code == 200 and ev_ok.json()["passed"] is True
    print("Phase 11 smoke test passed: trace -> redaction -> eval quality gate")
'
