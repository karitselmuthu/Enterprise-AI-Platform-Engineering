"""Fail-fast YAML and environment configuration for Phase 04 State & Agent Memory."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class StateConfigError(ValueError):
    """Raised when Phase 04 state/memory configuration is invalid."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_STATE_CONFIG = PHASE_ROOT / "config" / "state-targets.yaml"


@dataclass(frozen=True)
class StateSettings:
    """Validated runtime settings for 04-state-agent-memory."""

    phase_name: str = "04-state-agent-memory"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8004
    backend: str = "sqlite"
    db_path: str = str(PHASE_ROOT / ".state" / "phase04-state.db")
    standby_db_path: str = str(PHASE_ROOT / ".state" / "phase04-state-standby.db")
    table_name: str = "eaipe-phase04-state"
    default_ttl_seconds: int = 86400
    max_ttl_seconds: int = 2592000
    max_records_per_session: int = 100
    failover_enabled: bool = True
    redact_keys: tuple[str, ...] = ("token", "secret", "password", "api_key")
    p95_operation_latency_ms: float = 50.0
    memory_limit_mb: int = 256
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"


PhaseSettings = StateSettings


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise StateConfigError(f"Missing state config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise StateConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise StateConfigError(f"State config root in {path} must be a mapping")
    return loaded


def _parse_bool(raw: Any, field: str) -> bool:
    if isinstance(raw, bool):
        return raw
    text = str(raw).strip().lower()
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    raise StateConfigError(f"Invalid boolean value for {field}: {raw!r}")


def _resolve_db_path(raw: str) -> str:
    if raw == ":memory:":
        return raw
    p = Path(raw)
    return str(p if p.is_absolute() else (PHASE_ROOT / p))


def _validate(settings: StateSettings) -> StateSettings:
    if not 1 <= settings.port <= 65535:
        raise StateConfigError(f"Invalid port: {settings.port}")
    if settings.backend not in {"sqlite", "dynamodb"}:
        raise StateConfigError(f"Unsupported backend: {settings.backend}")
    if settings.default_ttl_seconds <= 0:
        raise StateConfigError("default_ttl_seconds must be positive")
    if settings.max_ttl_seconds < settings.default_ttl_seconds:
        raise StateConfigError("max_ttl_seconds must be >= default_ttl_seconds")
    if settings.max_records_per_session <= 0:
        raise StateConfigError("max_records_per_session must be positive")
    if settings.memory_limit_mb <= 0:
        raise StateConfigError("memory_limit_mb must be positive")
    return settings


def load_state_settings(
    config_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> StateSettings:
    """Load StateSettings from YAML with STATE_* environment overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    raw = _read_yaml(config_path or DEFAULT_STATE_CONFIG)
    st = raw.get("storage", {})
    targets = raw.get("targets", {})

    try:
        port = int(env.get("STATE_PORT", st.get("port", 8004)))
        default_ttl = int(
            env.get("STATE_DEFAULT_TTL_SECONDS", st.get("default_ttl_seconds", 86400))
        )
        max_ttl = int(env.get("STATE_MAX_TTL_SECONDS", st.get("max_ttl_seconds", 2592000)))
        max_records = int(
            env.get("STATE_MAX_RECORDS_PER_SESSION", st.get("max_records_per_session", 100))
        )
        p95_target = float(
            env.get("STATE_P95_LATENCY_MS", targets.get("p95_operation_latency_ms", 50.0))
        )
        mem_mb = int(env.get("STATE_MEMORY_LIMIT_MB", targets.get("memory_limit_mb", 256)))
    except (TypeError, ValueError) as exc:
        raise StateConfigError(f"Invalid numeric state override: {exc}") from exc

    failover = _parse_bool(
        env.get("STATE_FAILOVER_ENABLED", st.get("failover_enabled", True)),
        "STATE_FAILOVER_ENABLED",
    )
    redact_raw = st.get("redact_keys", ["token", "secret", "password", "api_key"])
    redact_keys = tuple(str(k).lower() for k in redact_raw)

    db_path = _resolve_db_path(
        str(env.get("STATE_DB_PATH", st.get("db_path", ".state/phase04-state.db")))
    )
    standby_path = _resolve_db_path(
        str(
            env.get(
                "STATE_STANDBY_DB_PATH",
                st.get("standby_db_path", ".state/phase04-state-standby.db"),
            )
        )
    )

    settings = StateSettings(
        environment=env.get("PLATFORM_ENV", st.get("environment", "local")),
        host=env.get("STATE_HOST", st.get("host", "127.0.0.1")),
        port=port,
        backend=str(env.get("STATE_BACKEND", st.get("backend", "sqlite"))).lower(),
        db_path=db_path,
        standby_db_path=standby_path,
        table_name=str(env.get("STATE_TABLE_NAME", st.get("table_name", "eaipe-phase04-state"))),
        default_ttl_seconds=default_ttl,
        max_ttl_seconds=max_ttl,
        max_records_per_session=max_records,
        failover_enabled=failover,
        redact_keys=redact_keys,
        p95_operation_latency_ms=p95_target,
        memory_limit_mb=mem_mb,
        aws_region=env.get("AWS_DEFAULT_REGION", "us-east-1"),
        localstack_endpoint=env.get("LOCALSTACK_ENDPOINT", "http://localhost:4566"),
    )
    return _validate(settings)
