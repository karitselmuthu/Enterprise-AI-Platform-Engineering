"""Shared pytest fixtures for Phase 10 Security, AI Governance & Runtime Guardrails."""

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

from application.main import create_security_app  # noqa: E402
from config.settings import SecuritySettings, load_security_settings  # noqa: E402


@pytest.fixture
def default_settings() -> SecuritySettings:
    """Fast local security settings for isolated tests."""
    return load_security_settings(
        env_overrides={
            "SEC_PORT": "8010",
            "SEC_FAIL_CLOSED": "true",
            "SEC_MAX_INPUT_CHARS": "8000",
            "SEC_BACKEND_MODE": "memory",
        }
    )


@pytest.fixture
def client(default_settings: SecuritySettings) -> Iterator[TestClient]:
    """Fresh isolated Phase 10 TestClient."""
    app = create_security_app(settings=default_settings)
    with TestClient(app) as tc:
        yield tc
