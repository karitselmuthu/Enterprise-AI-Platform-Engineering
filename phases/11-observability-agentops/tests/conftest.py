"""Shared pytest fixtures for Phase 11 Observability, AgentOps & Evaluation."""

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

from application.main import create_observability_app  # noqa: E402
from config.settings import ObservabilitySettings, load_observability_settings  # noqa: E402


@pytest.fixture
def default_settings() -> ObservabilitySettings:
    """Isolated local observability settings."""
    return load_observability_settings(
        env_overrides={
            "OBS_PORT": "8011",
            "OBS_BUFFER_MAX_EVENTS": "10",
            "OBS_MIN_EVAL_SCORE": "0.75",
        }
    )


@pytest.fixture
def client(default_settings: ObservabilitySettings) -> Iterator[TestClient]:
    """Fresh isolated Phase 11 TestClient."""
    app = create_observability_app(settings=default_settings)
    with TestClient(app) as tc:
        yield tc
