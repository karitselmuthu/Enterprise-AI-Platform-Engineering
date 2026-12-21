"""Shared pytest fixtures for Phase 14 Gate E platform integration tests."""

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

from application.main import create_integration_app  # noqa: E402
from config.settings import PlatformIntegrationSettings, load_integration_settings  # noqa: E402


@pytest.fixture
def default_settings() -> PlatformIntegrationSettings:
    """Isolated Gate E composition settings."""
    return load_integration_settings(env_overrides={"PLATFORM_PORT": "8014"})


@pytest.fixture
def client(default_settings: PlatformIntegrationSettings) -> Iterator[TestClient]:
    """Fresh isolated Phase 14 Gate E TestClient mounting Phases 01-13."""
    app = create_integration_app(settings=default_settings)
    with TestClient(app) as tc:
        yield tc
