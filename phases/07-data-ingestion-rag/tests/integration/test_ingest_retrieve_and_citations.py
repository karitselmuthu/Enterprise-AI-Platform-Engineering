"""Integration tests for Phase 07 document ingestion, deduplication, citations & no-answer."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.integration
def test_ingest_dedup_grounded_retrieval_and_no_answer(client: TestClient) -> None:
    assert client.get("/").status_code == 200
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/ready").json()["status"] == "ready"

    docs_lines = (
        (FIXTURES_DIR / "valid" / "documents.jsonl").read_text(encoding="utf-8").splitlines()
    )
    first_payload = json.loads(docs_lines[0])
    for line in docs_lines:
        res = client.post("/documents/ingest", json=json.loads(line))
        assert res.status_code == 200, res.text
        assert res.json()["doc_version"] == 1
        assert res.json()["deduplicated"] is False

    # Re-ingesting identical document deduplicates cleanly without creating v2.
    dup = client.post("/documents/ingest", json=first_payload)
    assert dup.status_code == 200
    assert dup.json()["deduplicated"] is True
    assert dup.json()["doc_version"] == 1

    queries = json.loads((FIXTURES_DIR / "synthetic" / "queries.json").read_text(encoding="utf-8"))
    for item in queries["answered_queries"]:
        ret = client.post(
            "/rag/retrieve",
            json={"tenant_id": "acme-fin", "query": item["query"], "top_k": 3},
        )
        assert ret.status_code == 200
        body = ret.json()
        assert body["answered"] is True
        assert body["citations"][0]["doc_id"] == item["expected_doc_id"]
        assert body["citations"][0]["doc_version"] == 1
        assert item["expected_doc_id"] in body["context_text"]

    no_ans = client.post(
        "/rag/retrieve",
        json={
            "tenant_id": "acme-fin",
            "query": queries["no_answer_query"]["query"],
            "min_similarity": queries["no_answer_query"]["min_similarity"],
        },
    )
    assert no_ans.status_code == 200
    assert no_ans.json()["answered"] is False
    assert no_ans.json()["no_answer_reason"] == "NO_RELEVANT_CHUNKS"
    assert no_ans.json()["hits"] == []
    assert no_ans.json()["citations"] == []
