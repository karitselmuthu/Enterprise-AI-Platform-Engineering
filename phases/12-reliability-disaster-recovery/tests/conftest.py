"""Shared pytest fixtures for Phase 12 Reliability, Failover & DR."""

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

from application.main import create_reliability_app  # noqa: E402
from config.settings import ReliabilitySettings, load_reliability_settings  # noqa: E402


@pytest.fixture
def default_settings() -> ReliabilitySettings:
    """Isolated local DR settings."""
    return load_reliability_settings(
        env_overrides={
            "DR_PORT": "8012",
            "DR_FAILOVER_THRESHOLD": "2",
            "DR_RTO_SECONDS": "5.0",
            "DR_RPO_SECONDS": "1.0",
        }
    )


@pytest.fixture
def client(default_settings: ReliabilitySettings) -> Iterator[TestClient]:
    """Fresh isolated Phase 12 TestClient."""
    app = create_reliability_app(settings=default_settings)
    with TestClient(app) as tc:
        yield tc
