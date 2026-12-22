"""Shared fixtures for Phase 15 AI SDLC (Gate F) test suites."""

import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PHASE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PHASE_ROOT.parents[1]
for p in (
    str(PHASE_ROOT / "src"),
    str(REPO_ROOT / "shared" / "src"),
    str(REPO_ROOT / "reference-app" / "src"),
):
    if p not in sys.path:
        sys.path.insert(0, p)

from application.main import create_sdlc_app  # noqa: E402
from config.settings import load_sdlc_settings  # noqa: E402


@pytest.fixture()
def sdlc_client() -> Iterator[TestClient]:
    """Start an isolated Phase 15 Gate F FastAPI app bridging Phases 01-14."""
    app = create_sdlc_app(settings=load_sdlc_settings())
    with TestClient(app) as client:
        yield client
