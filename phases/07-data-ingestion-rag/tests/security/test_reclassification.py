"""Classification changes must take effect, including after failures and restarts."""

import pytest
from application.ingestion_service import RagServiceError
from application.main import create_rag_app
from application.models import IngestDocumentRequest
from handlers.vector_store import InMemoryVectorIndex

TEXT = "Gold tier requests must complete within 200ms."


def _request(level: str) -> IngestDocumentRequest:
    return IngestDocumentRequest(
        tenant_id="acme-fin", doc_id="d1", title="SLA", content=TEXT, classification=level
    )


def _assert_restricted_only(container) -> None:
    vector = container.embedder.embed(TEXT)
    index = container.vector_index
    assert index.search("acme-fin", vector, {"public"}, 5, 0.0) == []
    assert index.search("acme-fin", vector, {"restricted"}, 5, 0.0)


@pytest.mark.security
def test_same_content_reclassified_is_not_deduplicated(default_settings) -> None:
    container = create_rag_app(default_settings).state.container
    for level in ("public", "restricted"):
        assert container.ingestion.ingest(_request(level)).deduplicated is False
    _assert_restricted_only(container)


@pytest.mark.security
def test_reclassification_retry_after_failed_indexing_is_not_deduplicated(
    default_settings,
) -> None:
    container = create_rag_app(default_settings).state.container
    container.ingestion.ingest(_request("public"))

    container.vector_index.set_available(False)
    with pytest.raises(RagServiceError):
        container.ingestion.ingest(_request("restricted"))
    container.vector_index.set_available(True)

    assert container.ingestion.ingest(_request("restricted")).deduplicated is False
    _assert_restricted_only(container)


@pytest.mark.security
def test_document_version_continues_after_restart(default_settings) -> None:
    index = InMemoryVectorIndex()
    before = create_rag_app(default_settings, vector_index=index).state.container
    assert before.ingestion.ingest(_request("public")).doc_version == 1

    # A new app has empty local state but shares the durable index.
    after = create_rag_app(default_settings, vector_index=index).state.container
    assert after.ingestion.ingest(_request("restricted")).doc_version == 2
    _assert_restricted_only(after)
