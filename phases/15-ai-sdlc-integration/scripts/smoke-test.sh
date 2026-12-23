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

    # 1. Closed-loop AI SDLC pipeline flow (triage..sre)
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

    # 2. Platform-side Candidate -> Artifact -> Eval -> Promote -> Rollback flow
    cand = client.post(
        "/sdlc/candidates/submit",
        json={
            "candidate_id": "cand-smoke-1",
            "prompt_version": "prompt-v1.5",
            "model_version": "balanced-std-v2",
            "idempotency_key": "idem-smoke-1",
            "artifact_payload": {"entrypoint": "sdlc_agent.py", "commit_sha": "smoke01"},
            "evaluation_metrics": {"eval_score": 0.90, "groundedness": 0.92, "latency_ms": 110.0},
            "auto_promote": True,
            "correlation_id": "corr-cand-smoke-1",
        },
    ).json()
    assert cand["state"] == "promoted"
    assert cand["promotion_decision"] == "PROMOTED"
    assert "artifact_s3_uri" in cand["evidence_links"]

    rb = client.post(
        "/sdlc/candidates/rollback",
        json={"reason": "Smoke rollback verification"},
    ).json()
    assert rb["decision"] == "ROLLED_BACK"
    assert rb["active_version"] == "cand-baseline-v1.0.0"

    print("Phase 15 Gate F smoke test passed: AI SDLC + candidate promote/rollback verified")
'
