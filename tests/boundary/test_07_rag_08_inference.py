"""Boundary integration tests: 07 Data Ingestion & RAG + 08 Model Inference (B-07)."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_rag_context_citations_and_no_answer_contract_with_inference(phase_loader) -> None:
    p7 = phase_loader(
        "07-data-ingestion-rag",
        {
            "application.main": ["create_rag_app"],
            "config.settings": ["load_rag_settings"],
        },
    )
    p8 = phase_loader(
        "08-model-inference-routing",
        {
            "application.main": ["create_inference_app"],
            "config.settings": ["load_inference_settings"],
        },
    )

    rag_app = p7["create_rag_app"](settings=p7["load_rag_settings"]())
    inf_app = p8["create_inference_app"](settings=p8["load_inference_settings"]())

    with TestClient(rag_app) as rag_client, TestClient(inf_app) as inf_client:
        ing = rag_client.post(
            "/documents/ingest",
            json={
                "tenant_id": "acme-fin",
                "doc_id": "sla-tier-gold",
                "title": "Enterprise Gold SLA",
                "content_type": "text/markdown",
                "content": (
                    "# Gold SLA\n"
                    "Gold SLA endpoints guarantee 200ms P95 latency and 365 day immutable audit "
                    "logging."
                ),
                "classification": "internal",
            },
        )
        assert ing.status_code == 200

        # 1. Grounded path: Phase 07 retrieves chunks & citations -> Phase 08 preserves them.
        rag_hit = rag_client.post(
            "/rag/retrieve",
            json={
                "tenant_id": "acme-fin",
                "query": "What are Gold SLA latency and audit logging guarantees?",
                "top_k": 3,
                "min_similarity": 0.15,
            },
        ).json()
        assert rag_hit["answered"] is True
        assert rag_hit["citations"][0]["doc_id"] == "sla-tier-gold"

        inf_ok = inf_client.post(
            "/inference/complete",
            json={
                "tenant_id": "acme-fin",
                "task_class": "rag-qa",
                "prompt": "State Gold SLA guarantees clearly.",
                "context_chunks": [rag_hit["context_text"]],
                "citations": rag_hit["citations"],
                "rag_answered": rag_hit["answered"],
            },
        )
        assert inf_ok.status_code == 200
        ok_body = inf_ok.json()
        assert ok_body["abstained"] is False
        assert ok_body["routed_model"] == "balanced-std"
        assert ok_body["citations"][0]["doc_id"] == "sla-tier-gold"
        assert "sla-tier-gold" in ok_body["output_text"]

        # 2. No-answer path: Phase 07 returns answered=False -> Phase 08 abstains cleanly.
        rag_empty = rag_client.post(
            "/rag/retrieve",
            json={
                "tenant_id": "acme-fin",
                "query": "deep sea oceanographic trench depth",
                "min_similarity": 0.50,
            },
        ).json()
        assert rag_empty["answered"] is False
        assert rag_empty["no_answer_reason"] == "NO_RELEVANT_CHUNKS"

        inf_abstain = inf_client.post(
            "/inference/complete",
            json={
                "tenant_id": "acme-fin",
                "task_class": "rag-qa",
                "prompt": "Answer question using enterprise policy docs.",
                "context_chunks": [],
                "citations": rag_empty["citations"],
                "rag_answered": rag_empty["answered"],
            },
        )
        assert inf_abstain.status_code == 200
        abstain_body = inf_abstain.json()
        assert abstain_body["abstained"] is True
        assert abstain_body["abstention_reason"] == "INSUFFICIENT_RAG_CONTEXT"
        assert abstain_body["citations"] == []
        assert abstain_body["usage"]["total_tokens"] == 0
