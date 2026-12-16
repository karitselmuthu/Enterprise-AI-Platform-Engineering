"""Fail-fast YAML and environment configuration for Phase 02 Compute & Runtime."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class RuntimeConfigError(ValueError):
    """Raised when Phase 02 runtime configuration is invalid or unsafe."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RUNTIME_CONFIG = PHASE_ROOT / "config" / "runtime-targets.yaml"


@dataclass(frozen=True)
class RuntimeSettings:
    """Validated runtime configuration for 02-compute-runtime."""

    phase_name: str = "02-compute-runtime"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8002
    max_concurrent_tasks: int = 8
    task_timeout_seconds: float = 2.0
    shutdown_grace_seconds: float = 5.0
    memory_limit_mb: int = 256
    cpu_limit: float = 0.5
    startup_delay_seconds: float = 0.0
    max_startup_ms: float = 1000.0
    p95_task_latency_ms: float = 100.0
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise RuntimeConfigError(f"Missing runtime config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise RuntimeConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise RuntimeConfigError(f"Runtime config root in {path} must be a mapping")
    return loaded


def _validate(settings: RuntimeSettings) -> RuntimeSettings:
    if not 1 <= settings.port <= 65535:
        raise RuntimeConfigError(f"Invalid port: {settings.port}")
    if settings.max_concurrent_tasks <= 0:
        raise RuntimeConfigError("max_concurrent_tasks must be positive")
    if settings.task_timeout_seconds <= 0:
        raise RuntimeConfigError("task_timeout_seconds must be positive")
    if settings.shutdown_grace_seconds <= 0:
        raise RuntimeConfigError("shutdown_grace_seconds must be positive")
    if settings.memory_limit_mb <= 0:
        raise RuntimeConfigError("memory_limit_mb must be positive")
    if settings.cpu_limit <= 0:
        raise RuntimeConfigError("cpu_limit must be positive")
    if settings.startup_delay_seconds < 0:
        raise RuntimeConfigError("startup_delay_seconds cannot be negative")
    return settings


def load_runtime_settings(
    config_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> RuntimeSettings:
    """Load RuntimeSettings from YAML with RUNTIME_* env overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    raw = _read_yaml(config_path or DEFAULT_RUNTIME_CONFIG)
    rt = raw.get("runtime", {})
    targets = raw.get("targets", {})

    try:
        port = int(env.get("RUNTIME_PORT", rt.get("port", 8002)))
        max_conc = int(env.get("RUNTIME_MAX_CONCURRENT_TASKS", rt.get("max_concurrent_tasks", 8)))
        timeout_s = float(
            env.get("RUNTIME_TASK_TIMEOUT_SECONDS", rt.get("task_timeout_seconds", 2.0))
        )
        grace_s = float(
            env.get("RUNTIME_SHUTDOWN_GRACE_SECONDS", rt.get("shutdown_grace_seconds", 5.0))
        )
        mem_mb = int(env.get("RUNTIME_MEMORY_LIMIT_MB", rt.get("memory_limit_mb", 256)))
        cpu = float(env.get("RUNTIME_CPU_LIMIT", rt.get("cpu_limit", 0.5)))
        startup_delay = float(
            env.get("RUNTIME_STARTUP_DELAY_SECONDS", rt.get("startup_delay_seconds", 0.0))
        )
    except (TypeError, ValueError) as exc:
        raise RuntimeConfigError(f"Invalid numeric runtime override: {exc}") from exc

    settings = RuntimeSettings(
        environment=env.get("PLATFORM_ENV", rt.get("environment", "local")),
        host=env.get("RUNTIME_HOST", rt.get("host", "127.0.0.1")),
        port=port,
        max_concurrent_tasks=max_conc,
        task_timeout_seconds=timeout_s,
        shutdown_grace_seconds=grace_s,
        memory_limit_mb=mem_mb,
        cpu_limit=cpu,
        startup_delay_seconds=startup_delay,
        max_startup_ms=float(targets.get("max_startup_ms", 1000.0)),
        p95_task_latency_ms=float(targets.get("p95_task_latency_ms", 100.0)),
        aws_region=env.get("AWS_DEFAULT_REGION", "us-east-1"),
        localstack_endpoint=env.get("LOCALSTACK_ENDPOINT", "http://localhost:4566"),
    )
    return _validate(settings)


PhaseSettings = RuntimeSettings
