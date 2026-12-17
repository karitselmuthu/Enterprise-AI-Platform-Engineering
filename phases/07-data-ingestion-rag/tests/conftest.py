"""Shared pytest fixtures for Phase 07 Data Ingestion & RAG."""

import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PHASE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PHASE_ROOT.parent.parent
for candidate in (
    PHASE_ROOT / "src",
    REPO_ROOT / "shared" / "src",
    REPO_ROOT / "reference-app" / "src",
):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from application.main import create_rag_app  # noqa: E402
from config.settings import RagSettings, load_rag_settings  # noqa: E402


@pytest.fixture
def default_settings() -> RagSettings:
    """Fast local settings with small chunking limits for boundary/unit tests."""
    return load_rag_settings(
        env_overrides={
            "RAG_CHUNK_SIZE_CHARS": "160",
            "RAG_CHUNK_OVERLAP_CHARS": "32",
            "RAG_MAX_FILE_BYTES": "65536",
        }
    )


@pytest.fixture
def client(default_settings: RagSettings) -> Iterator[TestClient]:
    """Fresh isolated FastAPI RAG TestClient."""
    app = create_rag_app(settings=default_settings)
    with TestClient(app) as tc:
        yield tc
