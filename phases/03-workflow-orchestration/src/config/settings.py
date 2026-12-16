"""Fail-fast YAML and environment configuration for Phase 03 Workflow Orchestration."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class WorkflowConfigError(ValueError):
    """Raised when Phase 03 workflow orchestration configuration is invalid."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_WORKFLOW_CONFIG = PHASE_ROOT / "config" / "workflow-targets.yaml"
DEFAULT_ASL_PATH = PHASE_ROOT / "workflows" / "service-request.asl.json"


@dataclass(frozen=True)
class WorkflowSettings:
    """Validated configuration for 03-workflow-orchestration."""

    phase_name: str = "03-workflow-orchestration"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8003
    max_retries: int = 2
    retry_delay_seconds: float = 0.02
    retry_backoff_rate: float = 2.0
    step_timeout_seconds: float = 1.5
    max_active_executions: int = 50
    failover_enabled: bool = True
    redact_keys: tuple[str, ...] = ("token", "secret", "password", "api_key")
    p95_workflow_latency_ms: float = 150.0
    memory_limit_mb: int = 256
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"
    state_machine_arn: str = ""


PhaseSettings = WorkflowSettings


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise WorkflowConfigError(f"Missing workflow config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise WorkflowConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise WorkflowConfigError(f"Workflow config root in {path} must be a mapping")
    return loaded


def _parse_bool(raw: Any, field: str) -> bool:
    if isinstance(raw, bool):
        return raw
    text = str(raw).strip().lower()
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    raise WorkflowConfigError(f"Invalid boolean value for {field}: {raw!r}")


def _validate(settings: WorkflowSettings) -> WorkflowSettings:
    if not 1 <= settings.port <= 65535:
        raise WorkflowConfigError(f"Invalid port: {settings.port}")
    if settings.max_retries < 0:
        raise WorkflowConfigError("max_retries cannot be negative")
    if settings.retry_delay_seconds < 0:
        raise WorkflowConfigError("retry_delay_seconds cannot be negative")
    if settings.retry_backoff_rate < 1.0:
        raise WorkflowConfigError("retry_backoff_rate must be >= 1.0")
    if settings.step_timeout_seconds <= 0:
        raise WorkflowConfigError("step_timeout_seconds must be positive")
    if settings.max_active_executions <= 0:
        raise WorkflowConfigError("max_active_executions must be positive")
    if settings.memory_limit_mb <= 0:
        raise WorkflowConfigError("memory_limit_mb must be positive")
    return settings


def load_workflow_settings(
    config_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> WorkflowSettings:
    """Load WorkflowSettings from YAML with WORKFLOW_* env overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    raw = _read_yaml(config_path or DEFAULT_WORKFLOW_CONFIG)
    orch = raw.get("orchestrator", {})
    targets = raw.get("targets", {})

    try:
        port = int(env.get("WORKFLOW_PORT", orch.get("port", 8003)))
        max_retries = int(env.get("WORKFLOW_MAX_RETRIES", orch.get("max_retries", 2)))
        retry_delay = float(
            env.get("WORKFLOW_RETRY_DELAY_SECONDS", orch.get("retry_delay_seconds", 0.02))
        )
        backoff = float(
            env.get("WORKFLOW_RETRY_BACKOFF_RATE", orch.get("retry_backoff_rate", 2.0))
        )
        timeout_s = float(
            env.get("WORKFLOW_STEP_TIMEOUT_SECONDS", orch.get("step_timeout_seconds", 1.5))
        )
        max_active = int(
            env.get("WORKFLOW_MAX_ACTIVE_EXECUTIONS", orch.get("max_active_executions", 50))
        )
        p95_target = float(
            env.get("WORKFLOW_P95_LATENCY_MS", targets.get("p95_workflow_latency_ms", 150.0))
        )
        mem_mb = int(env.get("WORKFLOW_MEMORY_LIMIT_MB", targets.get("memory_limit_mb", 256)))
    except (TypeError, ValueError) as exc:
        raise WorkflowConfigError(f"Invalid numeric workflow override: {exc}") from exc

    failover = _parse_bool(
        env.get("WORKFLOW_FAILOVER_ENABLED", orch.get("failover_enabled", True)),
        "WORKFLOW_FAILOVER_ENABLED",
    )
    redact_raw = orch.get("redact_keys", ["token", "secret", "password", "api_key"])
    redact_keys = tuple(str(k).lower() for k in redact_raw)

    settings = WorkflowSettings(
        environment=env.get("PLATFORM_ENV", orch.get("environment", "local")),
        host=env.get("WORKFLOW_HOST", orch.get("host", "127.0.0.1")),
        port=port,
        max_retries=max_retries,
        retry_delay_seconds=retry_delay,
        retry_backoff_rate=backoff,
        step_timeout_seconds=timeout_s,
        max_active_executions=max_active,
        failover_enabled=failover,
        redact_keys=redact_keys,
        p95_workflow_latency_ms=p95_target,
        memory_limit_mb=mem_mb,
        aws_region=env.get("AWS_DEFAULT_REGION", "us-east-1"),
        localstack_endpoint=env.get("LOCALSTACK_ENDPOINT", "http://localhost:4566"),
        state_machine_arn=env.get("WORKFLOW_STATE_MACHINE_ARN", ""),
    )
    return _validate(settings)
