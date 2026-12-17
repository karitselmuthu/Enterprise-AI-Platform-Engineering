"""Negative tests for invalid configs, malformed/corrupt/unsupported/oversized documents."""

import json
from pathlib import Path

import pytest
from application.main import create_rag_app
from config.settings import RagConfigError, load_rag_settings
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.negative
def test_invalid_rag_config_overrides_fail_fast() -> None:
    data = json.loads((FIXTURES_DIR / "invalid" / "configs.json").read_text(encoding="utf-8"))
    for case in data["invalid_overrides"]:
        with pytest.raises(RagConfigError):
            load_rag_settings(env_overrides=case["env"])


@pytest.mark.negative
def test_invalid_documents_rejected_cleanly(client: TestClient) -> None:
    lines = (FIXTURES_DIR / "invalid" / "documents.jsonl").read_text(encoding="utf-8").splitlines()
    for line in lines:
        case = json.loads(line)
        res = client.post("/documents/ingest", json=case["payload"])
        assert res.status_code == case["expected_status"], res.text
        assert res.json()["error_code"] == case["expected_error"]


@pytest.mark.negative
def test_oversized_document_returns_413() -> None:
    cfg = load_rag_settings(env_overrides={"RAG_MAX_FILE_BYTES": "64"})
    with TestClient(create_rag_app(settings=cfg)) as tc:
        res = tc.post(
            "/documents/ingest",
            json={
                "tenant_id": "acme-fin",
                "doc_id": "too-big",
                "title": "Large Doc",
                "content_type": "text/plain",
                "content": "oversized " * 20,
            },
        )
        assert res.status_code == 413
        assert res.json()["error_code"] == "PAYLOAD_TOO_LARGE"
