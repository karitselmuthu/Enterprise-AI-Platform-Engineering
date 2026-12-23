"""Pytest fixtures for Phase 17 Enterprise Architecture & Production-Readiness Review."""

import sys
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

from application.main import create_prr_app  # noqa: E402
from config.settings import PhaseSettings  # noqa: E402


@pytest.fixture
def prr_client() -> TestClient:
    """Test client with fault toggles enabled strictly via test config."""
    settings = PhaseSettings(environment="test", allow_fault_injection=True)
    with TestClient(create_prr_app(settings)) as client:
        yield client


@pytest.fixture
def strict_prr_client() -> TestClient:
    """Default PRR client with fault injection disabled."""
    settings = PhaseSettings(environment="local", allow_fault_injection=False)
    with TestClient(create_prr_app(settings)) as client:
        yield client


@pytest.fixture
def prod_prr_client() -> TestClient:
    """Production client enforcing hard block on fault injection."""
    settings = PhaseSettings(environment="prod", allow_fault_injection=True)
    with TestClient(create_prr_app(settings)) as client:
        yield client
