#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"
export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
from fastapi.testclient import TestClient
from application.main import create_sdlc_app

with TestClient(create_sdlc_app()) as client:
    assert client.get("/health").status_code == 200
    assert client.get("/ready").json()["layers"] == 13
    res = client.post(
        "/sdlc/pipeline/execute",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "sdlc-lead-01",
            "role": "analyst",
            "release_target": "service-request-v1.5.0",
            "issues": [
                {
                    "id": "SHOP-1",
                    "title": "Guest checkout",
                    "description": "Let visitors pay without signing up using email and card.",
                    "acceptance": "Visitor completes payment without account; email receipt sent.",
                    "scope": "Checkout page only",
                    "dependencies": [],
                    "requester": "Head of Growth",
                },
                {
                    "id": "SHOP-2",
                    "title": "Saved carts",
                    "description": "Persist signed-in customer carts across devices for 30 days.",
                    "acceptance": "Cart survives sign-out and expires cleanly after 30 days.",
                    "scope": "Cart service only",
                    "dependencies": ["SHOP-1"],
                    "requester": "Head of Growth",
                },
            ],
            "proposed_rows": [
                ["1", "SHOP-2", "Start now", "Retention", "SHOP-1", "-"],
                ["2", "SHOP-1", "Start now", "Foundation", "none", "-"],
            ],
            "approve_release": True,
            "correlation_id": "corr-gate-f-smoke",
        },
    ).json()
    assert res["status"] == "COMPLETED"
    assert res["approved_scope"] == ["SHOP-1", "SHOP-2"]
    assert res["eval_passed"] is True
    assert res["release_status"] == "PROMOTED"
    assert len(res["stages_executed"]) == 6
    print("Phase 15 Gate F smoke test passed: 6 AI SDLC stages + ordering.py executed end-to-end")
'
