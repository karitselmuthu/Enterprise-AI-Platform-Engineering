"""Fail-fast YAML and environment configuration for Phase 09 Agent Runtime & Tools."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class AgentConfigError(ValueError):
    """Raised when Phase 09 agent runtime configuration fails validation."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RUNTIME_CONFIG = PHASE_ROOT / "config" / "runtime-targets.yaml"


@dataclass(frozen=True)
class AgentRuntimeSettings:
    """Validated runtime settings for 09-agent-runtime-tools."""

    phase_name: str = "09-agent-runtime-tools"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8009
    default_max_steps: int = 6
    default_max_tool_calls: int = 5
    max_duplicate_tool_calls: int = 2
    tool_timeout_seconds: float = 0.25
    max_tool_retries: int = 1
    dynamodb_table_name: str = "eaipe-phase09-agent-sessions-local"
    agent_run_p95_latency_ms: float = 50.0
    memory_limit_mb: int = 256
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"


PhaseSettings = AgentRuntimeSettings


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise AgentConfigError(f"Missing agent runtime config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise AgentConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise AgentConfigError(f"Config root in {path} must be a mapping")
    return loaded


def _validate(settings: AgentRuntimeSettings) -> AgentRuntimeSettings:
    if not 1 <= settings.port <= 65535:
        raise AgentConfigError(f"Invalid port: {settings.port}")
    if settings.default_max_steps <= 0:
        raise AgentConfigError("default_max_steps must be positive")
    if settings.default_max_tool_calls < 0:
        raise AgentConfigError("default_max_tool_calls cannot be negative")
    if settings.max_duplicate_tool_calls <= 0:
        raise AgentConfigError("max_duplicate_tool_calls must be positive")
    if settings.tool_timeout_seconds <= 0.0:
        raise AgentConfigError("tool_timeout_seconds must be positive")
    if settings.max_tool_retries < 0:
        raise AgentConfigError("max_tool_retries cannot be negative")
    if settings.memory_limit_mb <= 0:
        raise AgentConfigError("memory_limit_mb must be positive")
    return settings


def load_agent_settings(
    config_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> AgentRuntimeSettings:
    """Load AgentRuntimeSettings from YAML with AGENT_* environment overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    raw = _read_yaml(config_path or DEFAULT_RUNTIME_CONFIG)
    rt = raw.get("runtime", {})
    targets = raw.get("targets", {})

    try:
        port = int(env.get("AGENT_PORT", rt.get("port", 8009)))
        max_steps = int(env.get("AGENT_MAX_STEPS", rt.get("default_max_steps", 6)))
        max_calls = int(env.get("AGENT_MAX_TOOL_CALLS", rt.get("default_max_tool_calls", 5)))
        max_dups = int(
            env.get("AGENT_MAX_DUPLICATE_CALLS", rt.get("max_duplicate_tool_calls", 2))
        )
        timeout_s = float(
            env.get("AGENT_TOOL_TIMEOUT_SECONDS", rt.get("tool_timeout_seconds", 0.25))
        )
        retries = int(env.get("AGENT_MAX_TOOL_RETRIES", rt.get("max_tool_retries", 1)))
        p95_ms = float(
            env.get("AGENT_P95_LATENCY_MS", targets.get("agent_run_p95_latency_ms", 50.0))
        )
        mem_mb = int(env.get("AGENT_MEMORY_LIMIT_MB", targets.get("memory_limit_mb", 256)))
    except (TypeError, ValueError) as exc:
        raise AgentConfigError(f"Invalid numeric agent runtime override: {exc}") from exc

    settings = AgentRuntimeSettings(
        environment=env.get("PLATFORM_ENV", rt.get("environment", "local")),
        host=env.get("AGENT_HOST", rt.get("host", "127.0.0.1")),
        port=port,
        default_max_steps=max_steps,
        default_max_tool_calls=max_calls,
        max_duplicate_tool_calls=max_dups,
        tool_timeout_seconds=timeout_s,
        max_tool_retries=retries,
        dynamodb_table_name=env.get(
            "AGENT_DDB_TABLE",
            rt.get("dynamodb_table_name", "eaipe-phase09-agent-sessions-local"),
        ),
        agent_run_p95_latency_ms=p95_ms,
        memory_limit_mb=mem_mb,
        aws_region=env.get("AWS_DEFAULT_REGION", "us-east-1"),
        localstack_endpoint=env.get("LOCALSTACK_ENDPOINT", "http://localhost:4566"),
    )
    return _validate(settings)
