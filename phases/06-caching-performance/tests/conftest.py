"""Shared test fixtures for Phase 06 Caching & Performance."""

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

from application.main import create_cache_app  # noqa: E402
from config.settings import CacheSettings, load_cache_settings  # noqa: E402

FIXTURES_DIR = PHASE_ROOT / "fixtures"


@pytest.fixture
def default_settings() -> CacheSettings:
    """Fast local settings with small deterministic origin latency for tests."""
    return load_cache_settings(
        env_overrides={
            "CACHE_ORIGIN_DELAY_MS": "12.0",
            "CACHE_MAX_ENTRIES": "16",
            "CACHE_DEFAULT_TTL_SECONDS": "60.0",
        }
    )


@pytest.fixture
def client(default_settings: CacheSettings) -> Iterator[TestClient]:
    """TestClient wired to a fresh isolated CacheService."""
    app = create_cache_app(settings=default_settings)
    with TestClient(app) as tc:
        yield tc
