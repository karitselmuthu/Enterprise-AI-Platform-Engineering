"""Unit tests for Phase 07 config, parser, overlapping chunker, and S3 mirror."""

from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from config.settings import RagConfigError, RagSettings, load_rag_settings
from handlers.chunker import chunk_text
from handlers.parser import DocumentValidationError, parse_document
from handlers.vector_store import RawS3Document, S3DocumentAdapter


def test_load_rag_settings_defaults_and_validation() -> None:
    cfg = load_rag_settings(env_overrides={})
    assert isinstance(cfg, RagSettings)
    assert cfg.phase_name == "07-data-ingestion-rag"
    assert cfg.port == 8007
    assert cfg.embedding_dim == 64

    with pytest.raises(RagConfigError):
        load_rag_settings(env_overrides={"RAG_CHUNK_OVERLAP_CHARS": "400"})


def test_chunk_text_creates_overlapping_clean_windows() -> None:
    words = " ".join(f"policyword{i}" for i in range(45))
    chunks = chunk_text(words, chunk_size_chars=100, chunk_overlap_chars=24)
    assert len(chunks) >= 4
    assert chunks[0].chunk_index == 0
    assert chunks[1].char_start < chunks[0].char_end


def test_parse_document_normalizes_json_and_rejects_oversized() -> None:
    parsed = parse_document(
        content='{"tier": "gold", "sla_ms": 200}',
        content_type="application/json",
        max_file_bytes=4096,
    )
    assert "tier: gold" in parsed.normalized_text
    with pytest.raises(DocumentValidationError) as exc_info:
        parse_document(content="x" * 100, content_type="text/plain", max_file_bytes=50)
    assert exc_info.value.status_code == 413


def test_s3_document_adapter_mirrors_raw_object_to_boto3() -> None:
    cfg = load_rag_settings(env_overrides={})
    mock_s3 = MagicMock()
    adapter = S3DocumentAdapter(cfg, s3_client=mock_s3)
    rec = RawS3Document(
        tenant_id="acme-fin",
        doc_id="doc-1",
        doc_version=1,
        title="Title",
        content_type="text/plain",
        content="hello policy",
        content_sha256="abc",
        source_uri="s3://bucket/key",
        s3_key="acme-fin/doc-1/v1/document",
        classification="internal",
        ingested_at=datetime.now(UTC),
    )
    adapter.put_raw(rec)
    mock_s3.put_object.assert_called_once()
