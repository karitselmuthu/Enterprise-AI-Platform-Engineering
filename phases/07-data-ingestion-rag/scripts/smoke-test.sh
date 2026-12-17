#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"

export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
from fastapi.testclient import TestClient
from application.main import create_rag_app

app = create_rag_app()
with TestClient(app) as client:
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200

    ingest = client.post(
        "/documents/ingest",
        json={
            "tenant_id": "acme-fin",
            "doc_id": "sla-policy-2026",
            "title": "Enterprise SLA Tier Gold Policy",
            "content_type": "text/markdown",
            "content": (
                "# Gold SLA Policy\n"
                "Gold tier requests require 200ms P95 latency and 365 day audit retention."
            ),
            "classification": "internal",
        },
    )
    assert ingest.status_code == 200, ingest.text
    assert ingest.json()["doc_version"] == 1
    assert ingest.json()["chunk_count"] >= 1

    dup = client.post(
        "/documents/ingest",
        json={
            "tenant_id": "acme-fin",
            "doc_id": "sla-policy-2026",
            "title": "Enterprise SLA Tier Gold Policy",
            "content_type": "text/markdown",
            "content": (
                "# Gold SLA Policy\n"
                "Gold tier requests require 200ms P95 latency and 365 day audit retention."
            ),
            "classification": "internal",
        },
    )
    assert dup.status_code == 200 and dup.json()["deduplicated"] is True

    ret = client.post(
        "/rag/retrieve",
        json={
            "tenant_id": "acme-fin",
            "query": "What is the Gold SLA latency and audit retention?",
            "top_k": 3,
            "min_similarity": 0.15,
        },
    )
    assert ret.status_code == 200, ret.text
    body = ret.json()
    assert body["answered"] is True
    assert body["citations"][0]["doc_id"] == "sla-policy-2026"

    miss = client.post(
        "/rag/retrieve",
        json={
            "tenant_id": "acme-fin",
            "query": "quantum submarine recipe",
            "top_k": 3,
            "min_similarity": 0.5,
        },
    )
    assert miss.status_code == 200
    assert miss.json()["answered"] is False
    assert miss.json()["no_answer_reason"] == "NO_RELEVANT_CHUNKS"
    print("Phase 07 smoke test passed: ingest -> dedup -> grounded citation -> no-answer")
'
