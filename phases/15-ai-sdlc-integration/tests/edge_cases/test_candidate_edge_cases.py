"""Edge-case tests for malformed artifacts, immutable manifest checksums, and boundary values."""

import json
from pathlib import Path

import pytest
from application.artifacts import ArtifactStore, ImmutableArtifactError, MalformedArtifactError
from fastapi.testclient import TestClient
from handlers.localstack_clients import LocalPlatformAdapter

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.edge_case
def test_malformed_artifact_and_boundary_evaluation_pass(sdlc_client: TestClient) -> None:
    cand = json.loads((FIXTURES / "synthetic" / "candidate.json").read_text(encoding="utf-8"))
    valid_eval = json.loads((FIXTURES / "valid" / "eval-cases.json").read_text(encoding="utf-8"))

    # 1. Malformed artifact stops run cleanly before evaluation
    bad = sdlc_client.post(
        "/sdlc/candidates/submit",
        json={
            **cand,
            "candidate_id": "cand-malformed-art",
            "idempotency_key": "idem-malformed-art",
            "simulate_malformed_artifact": True,
        },
    ).json()
    assert bad["state"] == "failed"
    assert bad["reason_code"] == "MALFORMED_ARTIFACT"

    # 2. Boundary-value metrics (score == 0.70, groundedness == 0.75, latency == 350.0) pass
    bnd = sdlc_client.post(
        "/sdlc/candidates/submit",
        json={
            **cand,
            "candidate_id": "cand-boundary-pass",
            "idempotency_key": "idem-boundary-pass",
            "evaluation_metrics": valid_eval["boundary_exact"],
        },
    ).json()
    assert bnd["state"] == "approved"
    assert bnd["evaluation_result"]["passed"] is True


@pytest.mark.edge_case
def test_immutable_manifest_blocks_checksum_overwrite() -> None:
    store = ArtifactStore(LocalPlatformAdapter())
    store.store_manifest(
        candidate_id="cand-imm-1",
        prompt_version="p1",
        model_version="m1",
        build_id="build-1",
        payload={"a": 1},
    )
    with pytest.raises(ImmutableArtifactError, match="IMMUTABLE_ARTIFACT_VIOLATION"):
        store.store_manifest(
            candidate_id="cand-imm-1",
            prompt_version="p1",
            model_version="m1",
            build_id="build-1",
            payload={"a": 2},
        )
    with pytest.raises(MalformedArtifactError):
        store.verify_integrity("man-does-not-exist")
