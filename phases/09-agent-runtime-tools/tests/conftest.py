"""Shared pytest fixtures for Phase 09 Agent Runtime & Tool Execution."""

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

from application.main import create_agent_app  # noqa: E402
from config.settings import AgentRuntimeSettings, load_agent_settings  # noqa: E402


@pytest.fixture
def default_settings() -> AgentRuntimeSettings:
    """Fast local settings for deterministic agent testing."""
    return load_agent_settings(
        env_overrides={
            "AGENT_MAX_STEPS": "6",
            "AGENT_MAX_TOOL_CALLS": "5",
            "AGENT_MAX_DUPLICATE_CALLS": "2",
            "AGENT_TOOL_TIMEOUT_SECONDS": "0.05",
            "AGENT_MAX_TOOL_RETRIES": "1",
        }
    )


@pytest.fixture
def client(default_settings: AgentRuntimeSettings) -> Iterator[TestClient]:
    """Fresh isolated Phase 09 TestClient."""
    app = create_agent_app(settings=default_settings)
    with TestClient(app) as tc:
        yield tc
