"""Shared pytest fixtures for Phase 02 Compute & Runtime tests."""

import json
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

PHASE_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = PHASE_DIR.parents[1]

for mod_name in list(sys.modules):
    if mod_name == "application" or mod_name.startswith(("application.", "config.", "handlers.")):
        mod_file = getattr(sys.modules[mod_name], "__file__", "") or ""
        if mod_file and str(PHASE_DIR) not in mod_file:
            del sys.modules[mod_name]
    elif mod_name in {"config", "handlers"}:
        del sys.modules[mod_name]

for path in (
    str(ROOT_DIR / "shared" / "src"),
    str(ROOT_DIR / "reference-app" / "src"),
    str(PHASE_DIR / "src"),
):
    if path in sys.path:
        sys.path.remove(path)
    sys.path.insert(0, path)

from application.main import create_runtime_app  # noqa: E402
from config.settings import RuntimeSettings, load_runtime_settings  # noqa: E402


@pytest.fixture
def runtime_settings() -> RuntimeSettings:
    """Return default loaded RuntimeSettings."""
    return load_runtime_settings()


@pytest.fixture
def runtime_app(runtime_settings: RuntimeSettings):
    """Return an isolated FastAPI runtime app per test."""
    return create_runtime_app(settings=runtime_settings, instance_id="rt-test-01")


@pytest.fixture
def client(runtime_app) -> TestClient:
    """Return a TestClient bound to runtime_app."""
    with TestClient(runtime_app) as test_client:
        yield test_client


@pytest.fixture(name="load_jsonl")
def load_jsonl_fixture():
    """Load JSONL fixture rows relative to Phase 02 fixtures directory."""

    def _load(relative_path: str) -> list[dict[str, Any]]:
        target = PHASE_DIR / "fixtures" / relative_path
        return [
            json.loads(line)
            for line in target.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    return _load


@pytest.fixture(name="load_json")
def load_json_fixture():
    """Load JSON fixture file relative to Phase 02 fixtures directory."""

    def _load(relative_path: str) -> Any:
        target = PHASE_DIR / "fixtures" / relative_path
        return json.loads(target.read_text(encoding="utf-8"))

    return _load
