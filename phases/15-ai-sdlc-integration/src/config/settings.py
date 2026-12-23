"""Configuration settings for 15-ai-sdlc-integration."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class AiSdlcConfigError(ValueError):
    """Raised when Phase 15 AI SDLC configuration fails validation."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SDLC_CONFIG = PHASE_ROOT / "config" / "sdlc-targets.yaml"


@dataclass(frozen=True)
class AiSdlcSettings:
    """Environment-aware configuration for 15-ai-sdlc-integration."""

    phase_name: str = "15-ai-sdlc-integration"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8015
    default_tenant_id: str = "acme-fin"
    default_actor_id: str = "sdlc-lead-01"
    default_role: str = "analyst"
    default_workload: str = "ai-sdlc-gate-f"
    prompt_version: str = "prompt-v1.2"
    require_release_approval: bool = True
    min_eval_score: float = 0.70
    e2e_p95_latency_ms: float = 350.0
    memory_limit_mb: int = 512
    cpu_limit: float = 0.75
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"
    use_localstack: bool = False


PhaseSettings = AiSdlcSettings


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise AiSdlcConfigError(f"Missing AI SDLC config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise AiSdlcConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise AiSdlcConfigError(f"Config root in {path} must be a mapping")
    return loaded


def _validate(s: AiSdlcSettings) -> AiSdlcSettings:
    if not 1 <= s.port <= 65535:
        raise AiSdlcConfigError(f"Invalid port: {s.port}")
    if not 0.0 <= s.min_eval_score <= 1.0:
        raise AiSdlcConfigError(f"Invalid min_eval_score: {s.min_eval_score}")
    if s.e2e_p95_latency_ms <= 0 or s.memory_limit_mb <= 0 or s.cpu_limit <= 0:
        raise AiSdlcConfigError("Performance and resource bounds must be positive")
    return s


def load_sdlc_settings(
    config_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> AiSdlcSettings:
    """Load AiSdlcSettings from YAML with SDLC_* / PLATFORM_* environment overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    raw = _read_yaml(config_path or DEFAULT_SDLC_CONFIG)
    cfg = raw.get("sdlc", {})
    targets = raw.get("targets", {})

    try:
        port = int(env.get("SDLC_PORT", env.get("PLATFORM_PORT", cfg.get("port", 8015))))
        min_eval = float(env.get("SDLC_MIN_EVAL_SCORE", targets.get("min_eval_score", 0.70)))
        p95_ms = float(env.get("SDLC_E2E_P95_MS", targets.get("e2e_p95_latency_ms", 350.0)))
        mem_mb = int(env.get("SDLC_MEMORY_LIMIT_MB", targets.get("memory_limit_mb", 512)))
        cpu_lim = float(env.get("SDLC_CPU_LIMIT", targets.get("cpu_limit", 0.75)))
    except (TypeError, ValueError) as exc:
        raise AiSdlcConfigError(f"Invalid numeric SDLC override: {exc}") from exc

    raw_approval = env.get(
        "SDLC_REQUIRE_RELEASE_APPROVAL", str(cfg.get("require_release_approval", True))
    )
    req_approval = str(raw_approval).strip().lower() in ("1", "true", "yes")

    return _validate(
        AiSdlcSettings(
            environment=str(env.get("PLATFORM_ENV", cfg.get("environment", "local"))),
            host=str(env.get("SDLC_HOST", cfg.get("host", "127.0.0.1"))),
            port=port,
            default_tenant_id=str(
                env.get("SDLC_DEFAULT_TENANT", cfg.get("default_tenant_id", "acme-fin"))
            ),
            default_actor_id=str(
                env.get("SDLC_DEFAULT_ACTOR", cfg.get("default_actor_id", "sdlc-lead-01"))
            ),
            default_role=str(env.get("SDLC_DEFAULT_ROLE", cfg.get("default_role", "analyst"))),
            default_workload=str(
                env.get("SDLC_DEFAULT_WORKLOAD", cfg.get("default_workload", "ai-sdlc-gate-f"))
            ),
            prompt_version=str(
                env.get("SDLC_PROMPT_VERSION", cfg.get("prompt_version", "prompt-v1.2"))
            ),
            require_release_approval=req_approval,
            min_eval_score=min_eval,
            e2e_p95_latency_ms=p95_ms,
            memory_limit_mb=mem_mb,
            cpu_limit=cpu_lim,
            aws_region=str(env.get("AWS_DEFAULT_REGION", "us-east-1")),
            localstack_endpoint=str(env.get("LOCALSTACK_ENDPOINT", "http://localhost:4566")),
            use_localstack=str(env.get("USE_LOCALSTACK", "false")).strip().lower()
            in ("1", "true", "yes"),
        )
    )
