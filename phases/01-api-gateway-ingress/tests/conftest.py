"""Shared pytest fixtures for Phase 01 API Gateway tests."""

import json
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

PHASE_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = PHASE_DIR.parents[1]

for path in (
    str(ROOT_DIR / "shared" / "src"),
    str(ROOT_DIR / "reference-app" / "src"),
    str(PHASE_DIR / "src"),
):
    if path not in sys.path:
        sys.path.insert(0, path)

from application.main import create_app  # noqa: E402
from config.settings import GatewaySettings, load_settings  # noqa: E402
from handlers.authentication import issue_jwt  # noqa: E402


class FakeClock:
    """Deterministic clock for rate-limiter and recovery tests."""

    def __init__(self, initial: float = 1000.0) -> None:
        self.now = initial

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def gateway_settings() -> GatewaySettings:
    """Return default loaded GatewaySettings."""
    return load_settings()


@pytest.fixture
def gateway_app(gateway_settings: GatewaySettings):
    """Return an isolated FastAPI gateway application instance per test."""
    return create_app(settings=gateway_settings)


@pytest.fixture
def client(gateway_app) -> TestClient:
    """Return a TestClient bound to an isolated gateway_app."""
    with TestClient(gateway_app) as test_client:
        yield test_client


@pytest.fixture
def make_token(gateway_settings: GatewaySettings):
    """Factory issuing signed JWT tokens for test actors."""

    def _make(
        subject: str = "analyst-01",
        tenant_id: str = "acme-fin",
        role: str = "analyst",
        scopes: list[str] | None = None,
        expires_in_seconds: int = 3600,
        issuer: str | None = None,
        audience: str | None = None,
        secret: str | None = None,
    ) -> str:
        return issue_jwt(
            settings=gateway_settings,
            subject=subject,
            tenant_id=tenant_id,
            role=role,
            scopes=scopes if scopes is not None else ["requests:submit", "requests:validate"],
            expires_in_seconds=expires_in_seconds,
            issuer=issuer,
            audience=audience,
            secret=secret,
        )

    return _make


def load_jsonl(relative_path: str) -> list[dict[str, Any]]:
    """Load JSONL fixture rows relative to Phase 01 fixtures directory."""
    target = PHASE_DIR / "fixtures" / relative_path
    return [
        json.loads(line)
        for line in target.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def load_json(relative_path: str) -> Any:
    """Load JSON fixture file relative to Phase 01 fixtures directory."""
    target = PHASE_DIR / "fixtures" / relative_path
    return json.loads(target.read_text(encoding="utf-8"))


@pytest.fixture(name="load_jsonl")
def load_jsonl_fixture():
    """Return JSONL loader helper."""
    return load_jsonl


@pytest.fixture(name="load_json")
def load_json_fixture():
    """Return JSON loader helper."""
    return load_json


@pytest.fixture
def fake_clock() -> FakeClock:
    """Return a deterministic FakeClock instance."""
    return FakeClock(initial=100.0)
