"""Shared pytest fixtures for Phase 08 Model Inference & Routing."""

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

from application.main import create_inference_app  # noqa: E402
from config.settings import InferenceSettings, load_inference_settings  # noqa: E402


@pytest.fixture
def default_settings() -> InferenceSettings:
    """Fast local inference settings."""
    return load_inference_settings(env_overrides={"INF_TENANT_BUDGET_USD": "0.25"})


@pytest.fixture
def client(default_settings: InferenceSettings) -> Iterator[TestClient]:
    """Fresh isolated Phase 08 TestClient."""
    app = create_inference_app(settings=default_settings)
    with TestClient(app) as tc:
        yield tc
