"""Shared test fixtures for Phase 06 Caching & Performance."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from application.main import create_cache_app
from config.settings import CacheSettings, load_cache_settings
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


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
