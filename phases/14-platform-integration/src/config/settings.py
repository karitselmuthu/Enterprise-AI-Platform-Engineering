"""Configuration settings for 14-platform-integration."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class IntegrationConfigError(ValueError):
    """Raised when Phase 14 integration configuration fails validation."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INT_CONFIG = PHASE_ROOT / "config" / "integration-targets.yaml"


@dataclass(frozen=True)
class PlatformIntegrationSettings:
    """Environment-aware configuration for 14-platform-integration."""

    phase_name: str = "14-platform-integration"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8014
    default_tenant_id: str = "acme-fin"
    default_actor_id: str = "platform-analyst-01"
    default_role: str = "analyst"
    default_workload: str = "gate-e-platform"
    prompt_version: str = "prompt-v1.2"
    e2e_p95_latency_ms: float = 250.0
    memory_limit_mb: int = 512
    cpu_limit: float = 0.75
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"
    offline_evaluation: bool = False


PhaseSettings = PlatformIntegrationSettings


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise IntegrationConfigError(f"Missing integration config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise IntegrationConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise IntegrationConfigError(f"Config root in {path} must be a mapping")
    return loaded


def _validate(s: PlatformIntegrationSettings) -> PlatformIntegrationSettings:
    if not 1 <= s.port <= 65535:
        raise IntegrationConfigError(f"Invalid port: {s.port}")
    if s.e2e_p95_latency_ms <= 0:
        raise IntegrationConfigError("e2e_p95_latency_ms must be positive")
    if s.memory_limit_mb <= 0 or s.cpu_limit <= 0:
        raise IntegrationConfigError("Resource limits must be positive")
    return s


def load_integration_settings(
    config_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> PlatformIntegrationSettings:
    """Load PlatformIntegrationSettings from YAML with PLATFORM_* environment overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    raw = _read_yaml(config_path or DEFAULT_INT_CONFIG)
    cfg = raw.get("integration", {})
    targets = raw.get("targets", {})

    try:
        port = int(env.get("PLATFORM_PORT", cfg.get("port", 8014)))
        p95_ms = float(env.get("PLATFORM_E2E_P95_MS", targets.get("e2e_p95_latency_ms", 250.0)))
        mem_mb = int(env.get("PLATFORM_MEMORY_LIMIT_MB", targets.get("memory_limit_mb", 512)))
        cpu_lim = float(env.get("PLATFORM_CPU_LIMIT", targets.get("cpu_limit", 0.75)))
    except (TypeError, ValueError) as exc:
        raise IntegrationConfigError(f"Invalid numeric integration override: {exc}") from exc

    settings = PlatformIntegrationSettings(
        environment=str(env.get("PLATFORM_ENV", cfg.get("environment", "local"))),
        host=str(env.get("PLATFORM_HOST", cfg.get("host", "127.0.0.1"))),
        port=port,
        default_tenant_id=str(
            env.get("PLATFORM_DEFAULT_TENANT", cfg.get("default_tenant_id", "acme-fin"))
        ),
        default_actor_id=str(
            env.get("PLATFORM_DEFAULT_ACTOR", cfg.get("default_actor_id", "platform-analyst-01"))
        ),
        default_role=str(env.get("PLATFORM_DEFAULT_ROLE", cfg.get("default_role", "analyst"))),
        default_workload=str(
            env.get("PLATFORM_DEFAULT_WORKLOAD", cfg.get("default_workload", "gate-e-platform"))
        ),
        prompt_version=str(
            env.get("PLATFORM_PROMPT_VERSION", cfg.get("prompt_version", "prompt-v1.2"))
        ),
        e2e_p95_latency_ms=p95_ms,
        memory_limit_mb=mem_mb,
        cpu_limit=cpu_lim,
        aws_region=str(env.get("AWS_DEFAULT_REGION", "us-east-1")),
        localstack_endpoint=str(env.get("LOCALSTACK_ENDPOINT", "http://localhost:4566")),
        offline_evaluation=str(env.get("PLATFORM_OFFLINE_EVALUATION", "false")).strip().lower()
        in ("1", "true", "yes"),
    )
    return _validate(settings)
