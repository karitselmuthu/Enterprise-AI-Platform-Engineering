"""Fail-fast YAML and environment configuration for Phase 11 Observability & AgentOps."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class ObservabilityConfigError(ValueError):
    """Raised when Phase 11 observability configuration fails validation."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OBS_CONFIG = PHASE_ROOT / "config" / "observability-targets.yaml"


@dataclass(frozen=True)
class ObservabilitySettings:
    """Validated runtime settings for 11-observability-agentops."""

    phase_name: str = "11-observability-agentops"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8011
    buffer_max_events: int = 1000
    log_group_name: str = "/aws/eaipe/phase11/agentops"
    default_prompt_version: str = "prompt-v1.2"
    active_prompt_versions: tuple[str, ...] = ("prompt-v1.0", "prompt-v1.1", "prompt-v1.2")
    telemetry_p95_latency_ms: float = 15.0
    min_eval_score: float = 0.75
    max_eval_latency_ms: float = 1000.0
    memory_limit_mb: int = 256
    cpu_limit: float = 0.5
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"
    export_mode: str = "off"
    metric_namespace: str = "EAIPE/Phase11"


PhaseSettings = ObservabilitySettings


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ObservabilityConfigError(f"Missing observability config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ObservabilityConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise ObservabilityConfigError(f"Config root in {path} must be a mapping")
    return loaded


def _validate(s: ObservabilitySettings) -> ObservabilitySettings:
    if not 1 <= s.port <= 65535:
        raise ObservabilityConfigError(f"Invalid port: {s.port}")
    if s.buffer_max_events <= 0:
        raise ObservabilityConfigError("buffer_max_events must be positive")
    if s.telemetry_p95_latency_ms <= 0:
        raise ObservabilityConfigError("telemetry_p95_latency_ms must be positive")
    if not 0.0 <= s.min_eval_score <= 1.0:
        raise ObservabilityConfigError("min_eval_score must be in [0.0, 1.0]")
    if s.max_eval_latency_ms <= 0:
        raise ObservabilityConfigError("max_eval_latency_ms must be positive")
    if s.export_mode not in {"off", "aws", "localstack"}:
        raise ObservabilityConfigError(
            f"export_mode must be off, aws, or localstack, not {s.export_mode!r}"
        )
    if not s.metric_namespace.strip():
        raise ObservabilityConfigError("metric_namespace cannot be empty")
    if not s.active_prompt_versions:
        raise ObservabilityConfigError("active_prompt_versions cannot be empty")
    return s


def load_observability_settings(
    config_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> ObservabilitySettings:
    """Load ObservabilitySettings from YAML with OBS_* environment overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    raw = _read_yaml(config_path or DEFAULT_OBS_CONFIG)
    obs = raw.get("observability", {})
    targets = raw.get("targets", {})

    try:
        port = int(env.get("OBS_PORT", obs.get("port", 8011)))
        buffer_max = int(env.get("OBS_BUFFER_MAX_EVENTS", obs.get("buffer_max_events", 1000)))
        p95_ms = float(env.get("OBS_P95_LATENCY_MS", targets.get("telemetry_p95_latency_ms", 15.0)))
        min_eval = float(env.get("OBS_MIN_EVAL_SCORE", targets.get("min_eval_score", 0.75)))
        max_eval_lat = float(
            env.get("OBS_MAX_EVAL_LATENCY_MS", targets.get("max_eval_latency_ms", 1000.0))
        )
        mem_mb = int(env.get("OBS_MEMORY_LIMIT_MB", targets.get("memory_limit_mb", 256)))
        cpu_lim = float(env.get("OBS_CPU_LIMIT", targets.get("cpu_limit", 0.5)))
    except (TypeError, ValueError) as exc:
        raise ObservabilityConfigError(f"Invalid numeric observability override: {exc}") from exc

    versions = tuple(
        str(v)
        for v in obs.get("active_prompt_versions", ("prompt-v1.0", "prompt-v1.1", "prompt-v1.2"))
    )
    settings = ObservabilitySettings(
        environment=str(env.get("OBS_ENV", obs.get("environment", "local"))),
        host=str(env.get("OBS_HOST", obs.get("host", "127.0.0.1"))),
        port=port,
        buffer_max_events=buffer_max,
        log_group_name=str(
            env.get("OBS_LOG_GROUP", obs.get("log_group_name", "/aws/eaipe/phase11/agentops"))
        ),
        default_prompt_version=str(
            env.get("OBS_DEFAULT_PROMPT_VERSION", obs.get("default_prompt_version", "prompt-v1.2"))
        ),
        active_prompt_versions=versions,
        telemetry_p95_latency_ms=p95_ms,
        min_eval_score=min_eval,
        max_eval_latency_ms=max_eval_lat,
        memory_limit_mb=mem_mb,
        cpu_limit=cpu_lim,
        aws_region=str(env.get("AWS_DEFAULT_REGION", "us-east-1")),
        localstack_endpoint=str(env.get("OBS_LOCALSTACK_ENDPOINT", "http://localhost:4566")),
        export_mode=str(env.get("OBS_EXPORT_MODE", obs.get("export_mode", "off"))).strip().lower(),
        metric_namespace=str(
            env.get("OBS_METRIC_NAMESPACE", obs.get("metric_namespace", "EAIPE/Phase11"))
        ),
    )
    return _validate(settings)
