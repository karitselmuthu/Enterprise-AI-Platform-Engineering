"""Re-ingesting identical content with a stricter classification must take effect."""

import pytest
from application.main import create_rag_app
from application.models import IngestDocumentRequest


@pytest.mark.security
def test_same_content_reclassified_is_not_deduplicated(default_settings) -> None:
    container = create_rag_app(default_settings).state.container
    text = "Gold tier requests must complete within 200ms."
    for level in ("public", "restricted"):
        result = container.ingestion.ingest(
            IngestDocumentRequest(
                tenant_id="acme-fin",
                doc_id="d1",
                title="SLA",
                content=text,
                classification=level,
            )
        )
        assert result.deduplicated is False

    vector = container.embedder.embed(text)
    index = container.vector_index
    assert index.search("acme-fin", vector, {"public"}, 5, 0.0) == []
    assert index.search("acme-fin", vector, {"restricted"}, 5, 0.0)
