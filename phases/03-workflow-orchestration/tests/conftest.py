"""Shared pytest fixtures for Phase 03 Workflow Orchestration tests."""

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PHASE_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PHASE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from application.main import create_workflow_app  # noqa: E402
from config.settings import WorkflowSettings, load_workflow_settings  # noqa: E402


@pytest.fixture
def fixtures_dir() -> Path:
    return PHASE_ROOT / "fixtures"


@pytest.fixture
def workflow_settings() -> WorkflowSettings:
    return load_workflow_settings(
        env_overrides={
            "WORKFLOW_RETRY_DELAY_SECONDS": "0.0",
            "WORKFLOW_STEP_TIMEOUT_SECONDS": "0.25",
            "WORKFLOW_MAX_RETRIES": "2",
        }
    )


@pytest.fixture
def workflow_app(workflow_settings: WorkflowSettings):
    return create_workflow_app(workflow_settings)


@pytest.fixture
def client(workflow_app) -> TestClient:
    return TestClient(workflow_app)


@pytest.fixture
def load_json():
    return lambda path: json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def load_jsonl():
    return lambda path: [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
