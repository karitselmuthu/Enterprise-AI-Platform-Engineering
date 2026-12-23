"""Shared pytest fixtures for Phase 05 Messaging and Event Processing tests."""

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PHASE_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PHASE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from application.main import create_messaging_app  # noqa: E402
from config.settings import MessagingSettings, load_messaging_settings  # noqa: E402


@pytest.fixture
def fixtures_dir() -> Path:
    return PHASE_ROOT / "fixtures"


@pytest.fixture
def messaging_settings(tmp_path: Path) -> MessagingSettings:
    return load_messaging_settings(
        env_overrides={
            "MSG_VISIBILITY_TIMEOUT_SECONDS": "0.05",
            "MSG_MAX_RECEIVE_COUNT": "3",
            "MSG_MAX_QUEUE_DEPTH": "100",
            "MSG_IDEMPOTENCY_DB_PATH": str(tmp_path / "phase05-idempotency.db"),
        }
    )


@pytest.fixture
def messaging_app(messaging_settings: MessagingSettings):
    return create_messaging_app(messaging_settings)


@pytest.fixture
def client(messaging_app) -> TestClient:
    return TestClient(messaging_app)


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
