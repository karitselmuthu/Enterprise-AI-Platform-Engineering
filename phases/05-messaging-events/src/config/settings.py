"""Fail-fast YAML and environment configuration for Phase 05 Messaging & Events."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class MessagingConfigError(ValueError):
    """Raised when Phase 05 messaging configuration is invalid."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MESSAGING_CONFIG = PHASE_ROOT / "config" / "messaging-targets.yaml"


@dataclass(frozen=True)
class MessagingSettings:
    """Validated runtime settings for 05-messaging-events."""

    phase_name: str = "05-messaging-events"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8005
    backend: str = "memory"
    queue_name: str = "eaipe-phase05-events"
    dlq_name: str = "eaipe-phase05-events-dlq"
    max_receive_count: int = 3
    visibility_timeout_seconds: float = 35.0
    max_queue_depth: int = 500
    failover_enabled: bool = True
    redact_keys: tuple[str, ...] = ("token", "secret", "password", "api_key")
    p95_publish_consume_ms: float = 50.0
    memory_limit_mb: int = 256
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"
    queue_url: str = ""
    dlq_url: str = ""
    idempotency_backend: str = "sqlite"
    idempotency_db_path: str = ""
    idempotency_table_name: str = "eaipe-phase05-idempotency"
    idempotency_lease_seconds: float = 30.0
    idempotency_retention_seconds: int = 86400


PhaseSettings = MessagingSettings


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise MessagingConfigError(f"Missing messaging config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise MessagingConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise MessagingConfigError(f"Messaging config root in {path} must be a mapping")
    return loaded


def _parse_bool(raw: Any, field: str) -> bool:
    if isinstance(raw, bool):
        return raw
    text = str(raw).strip().lower()
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    raise MessagingConfigError(f"Invalid boolean value for {field}: {raw!r}")


def _validate(settings: MessagingSettings) -> MessagingSettings:
    if not 1 <= settings.port <= 65535:
        raise MessagingConfigError(f"Invalid port: {settings.port}")
    if settings.backend not in {"memory", "sqs"}:
        raise MessagingConfigError(f"Unsupported backend: {settings.backend}")
    if settings.max_receive_count <= 0:
        raise MessagingConfigError("max_receive_count must be positive")
    if settings.visibility_timeout_seconds <= 0:
        raise MessagingConfigError("visibility_timeout_seconds must be positive")
    if settings.max_queue_depth <= 0:
        raise MessagingConfigError("max_queue_depth must be positive")
    if settings.memory_limit_mb <= 0:
        raise MessagingConfigError("memory_limit_mb must be positive")
    if settings.idempotency_backend not in {"sqlite", "dynamodb"}:
        raise MessagingConfigError(
            f"Unsupported idempotency_backend: {settings.idempotency_backend}"
        )
    if settings.idempotency_backend == "dynamodb" and not settings.idempotency_table_name.strip():
        raise MessagingConfigError(
            "idempotency_table_name is required when idempotency_backend='dynamodb'"
        )
    if settings.idempotency_lease_seconds <= 0:
        raise MessagingConfigError("idempotency_lease_seconds must be positive")
    if settings.idempotency_retention_seconds <= 0:
        raise MessagingConfigError("idempotency_retention_seconds must be positive")
    return settings


def load_messaging_settings(
    config_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> MessagingSettings:
    """Load MessagingSettings from YAML with MSG_* environment overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    raw = _read_yaml(config_path or DEFAULT_MESSAGING_CONFIG)
    msg = raw.get("messaging", {})
    targets = raw.get("targets", {})

    try:
        port = int(env.get("MSG_PORT", msg.get("port", 8005)))
        max_recv = int(env.get("MSG_MAX_RECEIVE_COUNT", msg.get("max_receive_count", 3)))
        vis_s = float(
            env.get(
                "MSG_VISIBILITY_TIMEOUT_SECONDS",
                msg.get("visibility_timeout_seconds", 35.0),
            )
        )
        max_depth = int(env.get("MSG_MAX_QUEUE_DEPTH", msg.get("max_queue_depth", 500)))
        p95_ms = float(
            env.get("MSG_P95_PUBLISH_CONSUME_MS", targets.get("p95_publish_consume_ms", 50.0))
        )
        mem_mb = int(env.get("MSG_MEMORY_LIMIT_MB", targets.get("memory_limit_mb", 256)))
        lease_s = float(
            env.get(
                "MSG_IDEMPOTENCY_LEASE_SECONDS",
                msg.get("idempotency_lease_seconds", 30.0),
            )
        )
        retention_s = int(
            env.get(
                "MSG_IDEMPOTENCY_RETENTION_SECONDS",
                msg.get("idempotency_retention_seconds", 86400),
            )
        )
    except (TypeError, ValueError) as exc:
        raise MessagingConfigError(f"Invalid numeric messaging override: {exc}") from exc

    failover = _parse_bool(
        env.get("MSG_FAILOVER_ENABLED", msg.get("failover_enabled", True)),
        "MSG_FAILOVER_ENABLED",
    )
    redact_raw = msg.get("redact_keys", ["token", "secret", "password", "api_key"])
    redact_keys = tuple(str(k).lower() for k in redact_raw)

    backend = str(env.get("MSG_BACKEND", msg.get("backend", "memory"))).lower()
    raw_idem_backend = str(
        env.get(
            "MSG_IDEMPOTENCY_BACKEND",
            msg.get("idempotency_backend", "auto"),
        )
    ).lower()
    if raw_idem_backend == "auto":
        idempotency_backend = "dynamodb" if backend == "sqs" else "sqlite"
    else:
        idempotency_backend = raw_idem_backend

    settings = MessagingSettings(
        environment=env.get("PLATFORM_ENV", msg.get("environment", "local")),
        host=env.get("MSG_HOST", msg.get("host", "127.0.0.1")),
        port=port,
        backend=backend,
        queue_name=str(env.get("MSG_QUEUE_NAME", msg.get("queue_name", "eaipe-phase05-events"))),
        dlq_name=str(env.get("MSG_DLQ_NAME", msg.get("dlq_name", "eaipe-phase05-events-dlq"))),
        max_receive_count=max_recv,
        visibility_timeout_seconds=vis_s,
        max_queue_depth=max_depth,
        failover_enabled=failover,
        redact_keys=redact_keys,
        p95_publish_consume_ms=p95_ms,
        memory_limit_mb=mem_mb,
        aws_region=env.get("AWS_DEFAULT_REGION", "us-east-1"),
        localstack_endpoint=env.get("LOCALSTACK_ENDPOINT", "http://localhost:4566"),
        queue_url=str(env.get("MSG_QUEUE_URL", msg.get("queue_url", ""))),
        dlq_url=str(env.get("MSG_DLQ_URL", msg.get("dlq_url", ""))),
        idempotency_backend=idempotency_backend,
        idempotency_db_path=str(
            env.get("MSG_IDEMPOTENCY_DB_PATH", msg.get("idempotency_db_path", ""))
        ),
        idempotency_table_name=str(
            env.get(
                "MSG_IDEMPOTENCY_TABLE_NAME",
                msg.get("idempotency_table_name", "eaipe-phase05-idempotency"),
            )
        ),
        idempotency_lease_seconds=lease_s,
        idempotency_retention_seconds=retention_s,
    )
    return _validate(settings)
