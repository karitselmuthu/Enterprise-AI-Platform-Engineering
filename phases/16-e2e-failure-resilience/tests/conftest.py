"""Pytest fixtures for Phase 16 End-to-End Failure & Resilience Validation."""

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

from application.main import create_resilience_app  # noqa: E402
from config.settings import PhaseSettings  # noqa: E402


@pytest.fixture
def resilience_client() -> TestClient:
    """Client with test-config-only fault injection explicitly enabled."""
    settings = PhaseSettings(environment="test", allow_fault_injection=True, max_task_retries=2)
    with TestClient(create_resilience_app(settings)) as client:
        yield client


@pytest.fixture
def strict_resilience_client() -> TestClient:
    """Default client where fault injection is disabled (ALLOW_FAULT_INJECTION=false)."""
    settings = PhaseSettings(environment="local", allow_fault_injection=False, max_task_retries=2)
    with TestClient(create_resilience_app(settings)) as client:
        yield client


@pytest.fixture
def prod_resilience_client() -> TestClient:
    """Production-simulated client verifying faults stay permanently blocked even if toggled."""
    settings = PhaseSettings(environment="prod", allow_fault_injection=True, max_task_retries=2)
    with TestClient(create_resilience_app(settings)) as client:
        yield client
