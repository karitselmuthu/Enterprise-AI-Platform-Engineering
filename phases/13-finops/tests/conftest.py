"""Shared pytest fixtures for Phase 13 FinOps & Cost Optimization."""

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

from application.main import create_finops_app  # noqa: E402
from config.settings import FinOpsSettings, load_finops_settings  # noqa: E402


@pytest.fixture
def default_settings() -> FinOpsSettings:
    """Isolated local FinOps settings."""
    return load_finops_settings(
        env_overrides={
            "FINOPS_PORT": "8013",
            "FINOPS_DEFAULT_BUDGET_USD": "10.0",
            "FINOPS_ALERT_THRESHOLD_PCT": "80.0",
        }
    )


@pytest.fixture
def client(default_settings: FinOpsSettings) -> Iterator[TestClient]:
    """Fresh isolated Phase 13 TestClient."""
    app = create_finops_app(settings=default_settings)
    with TestClient(app) as tc:
        yield tc
