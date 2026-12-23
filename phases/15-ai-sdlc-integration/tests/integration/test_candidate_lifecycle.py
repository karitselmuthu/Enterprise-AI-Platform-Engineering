"""Integration tests for candidate build -> immutable S3 artifact -> eval -> promote flow."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from application.artifacts import ArtifactStore
from fastapi.testclient import TestClient
from handlers.localstack_clients import LocalPlatformAdapter

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.integration
def test_candidate_api_full_lifecycle_and_manifest_lookup(sdlc_client: TestClient) -> None:
    cand = json.loads((FIXTURES / "synthetic" / "candidate.json").read_text(encoding="utf-8"))
    res = sdlc_client.post("/sdlc/candidates/submit", json=cand)
    assert res.status_code == 200
    body = res.json()
    assert res.headers.get("X-Correlation-Id") == "corr-cand-fixture-001"
    assert body["state"] == "approved"
    assert body["build_status"] == "SUCCEEDED"
    assert body["evaluation_result"]["passed"] is True
    assert body["manifest"]["candidate_id"] == "cand-v1-5-0"
    assert "artifact_s3_uri" in body["evidence_links"]

    promo = sdlc_client.post(
        "/sdlc/candidates/promote",
        json={"candidate_id": "cand-v1-5-0", "approved_by": "qa-lead"},
    )
    assert promo.status_code == 200
    assert promo.json()["decision"] == "PROMOTED"
    assert promo.json()["active_version"] == "cand-v1-5-0@prompt-v1.5"

    fetched = sdlc_client.get("/sdlc/candidates/cand-v1-5-0").json()
    assert fetched["state"] == "promoted"
    assert fetched["active_version"] == "cand-v1-5-0@prompt-v1.5"


@pytest.mark.integration
def test_localstack_s3_adapter_client_roundtrip() -> None:
    """Exercise LocalPlatformAdapter boto3 LocalStack mode against mocked S3/Logs endpoints."""
    fake_s3 = MagicMock()
    fake_s3.list_buckets.return_value = {"Buckets": []}
    stored: dict[str, bytes] = {}

    def _put_object(Bucket: str, Key: str, Body: bytes) -> None:
        stored[f"{Bucket}/{Key}"] = Body

    def _get_object(Bucket: str, Key: str) -> dict[str, MagicMock]:
        body_mock = MagicMock()
        body_mock.read.return_value = stored[f"{Bucket}/{Key}"]
        return {"Body": body_mock}

    fake_s3.put_object.side_effect = _put_object
    fake_s3.get_object.side_effect = _get_object

    fake_logs = MagicMock()
    fake_logs.describe_log_groups.return_value = {"logGroups": []}

    with patch("handlers.localstack_clients.boto3.client") as mock_boto:
        mock_boto.side_effect = lambda svc, **_kw: fake_s3 if svc == "s3" else fake_logs
        adapter = LocalPlatformAdapter(use_localstack=True)
        store = ArtifactStore(adapter=adapter)
        manifest = store.store_manifest(
            candidate_id="cand-ls-1",
            prompt_version="prompt-v1.5",
            model_version="balanced-std",
            build_id="cb-ls-001",
            payload={"commit": "ls123"},
        )
        assert store.verify_integrity(manifest.manifest_id) is True
        fake_s3.create_bucket.assert_called_once()
        fake_s3.put_object.assert_called_once()
