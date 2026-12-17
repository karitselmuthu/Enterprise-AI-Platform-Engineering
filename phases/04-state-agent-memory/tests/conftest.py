"""Shared pytest fixtures for Phase 04 State and Agent Memory tests."""

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PHASE_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PHASE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from application.main import create_state_app  # noqa: E402
from config.settings import StateSettings, load_state_settings  # noqa: E402


@pytest.fixture
def fixtures_dir() -> Path:
    return PHASE_ROOT / "fixtures"


@pytest.fixture
def state_settings(tmp_path: Path) -> StateSettings:
    return load_state_settings(
        env_overrides={
            "STATE_DB_PATH": str(tmp_path / "primary.db"),
            "STATE_STANDBY_DB_PATH": str(tmp_path / "standby.db"),
            "STATE_MAX_RECORDS_PER_SESSION": "5",
        }
    )


@pytest.fixture
def state_app(state_settings: StateSettings):
    return create_state_app(state_settings)


@pytest.fixture
def client(state_app) -> TestClient:
    with TestClient(state_app) as test_client:
        yield test_client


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
