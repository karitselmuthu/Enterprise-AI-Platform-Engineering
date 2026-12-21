"""Fail-fast YAML and environment configuration for Phase 13 FinOps & Cost Optimization."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class FinOpsConfigError(ValueError):
    """Raised when Phase 13 FinOps configuration fails validation."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FINOPS_CONFIG = PHASE_ROOT / "config" / "finops-targets.yaml"


@dataclass(frozen=True)
class ModelRate:
    """Per-1k token pricing rates in USD."""

    per_1k_input_tokens: float
    per_1k_output_tokens: float


@dataclass(frozen=True)
class FinOpsSettings:
    """Validated runtime settings for 13-finops."""

    phase_name: str = "13-finops"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8013
    default_tenant_budget_usd: float = 10.0
    alert_threshold_pct: float = 80.0
    required_tags: tuple[str, ...] = ("tenant_id", "workload", "environment")
    compute_per_second: float = 0.0005
    finops_p95_latency_ms: float = 15.0
    memory_limit_mb: int = 256
    cpu_limit: float = 0.5
    model_rates: dict[str, ModelRate] | None = None
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"

    def __post_init__(self) -> None:
        if self.model_rates is None:
            object.__setattr__(
                self,
                "model_rates",
                {
                    "fast-lite": ModelRate(0.0002, 0.0006),
                    "balanced-std": ModelRate(0.0015, 0.0045),
                    "reasoning-pro": ModelRate(0.0150, 0.0450),
                },
            )


PhaseSettings = FinOpsSettings


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FinOpsConfigError(f"Missing finops config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise FinOpsConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise FinOpsConfigError(f"Config root in {path} must be a mapping")
    return loaded


def _validate(s: FinOpsSettings) -> FinOpsSettings:
    if not 1 <= s.port <= 65535:
        raise FinOpsConfigError(f"Invalid port: {s.port}")
    if s.default_tenant_budget_usd <= 0:
        raise FinOpsConfigError("default_tenant_budget_usd must be positive")
    if not 0 < s.alert_threshold_pct <= 100.0:
        raise FinOpsConfigError("alert_threshold_pct must be in (0, 100]")
    if s.compute_per_second < 0:
        raise FinOpsConfigError("compute_per_second cannot be negative")
    if not s.model_rates:
        raise FinOpsConfigError("model_rates cannot be empty")
    return s


def load_finops_settings(
    config_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> FinOpsSettings:
    """Load FinOpsSettings from YAML with FINOPS_* environment overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    raw = _read_yaml(config_path or DEFAULT_FINOPS_CONFIG)
    fin = raw.get("finops", {})
    targets = raw.get("targets", {})
    raw_rates = fin.get("rates_usd", {})

    try:
        port = int(env.get("FINOPS_PORT", fin.get("port", 8013)))
        budget = float(
            env.get("FINOPS_DEFAULT_BUDGET_USD", fin.get("default_tenant_budget_usd", 10.0))
        )
        alert_pct = float(
            env.get("FINOPS_ALERT_THRESHOLD_PCT", fin.get("alert_threshold_pct", 80.0))
        )
        comp_rate = float(
            env.get("FINOPS_COMPUTE_PER_SECOND", raw_rates.get("compute_per_second", 0.0005))
        )
        p95_ms = float(env.get("FINOPS_P95_LATENCY_MS", targets.get("finops_p95_latency_ms", 15.0)))
        mem_mb = int(env.get("FINOPS_MEMORY_LIMIT_MB", targets.get("memory_limit_mb", 256)))
        cpu_lim = float(env.get("FINOPS_CPU_LIMIT", targets.get("cpu_limit", 0.5)))
    except (TypeError, ValueError) as exc:
        raise FinOpsConfigError(f"Invalid numeric finops override: {exc}") from exc

    rates: dict[str, ModelRate] = {}
    for model_id, spec in raw_rates.items():
        if model_id == "compute_per_second" or not isinstance(spec, dict):
            continue
        rates[str(model_id)] = ModelRate(
            per_1k_input_tokens=float(spec.get("per_1k_input_tokens", 0.0)),
            per_1k_output_tokens=float(spec.get("per_1k_output_tokens", 0.0)),
        )

    settings = FinOpsSettings(
        environment=str(env.get("FINOPS_ENV", fin.get("environment", "local"))),
        host=str(env.get("FINOPS_HOST", fin.get("host", "127.0.0.1"))),
        port=port,
        default_tenant_budget_usd=budget,
        alert_threshold_pct=alert_pct,
        required_tags=tuple(
            str(t) for t in fin.get("required_tags", ("tenant_id", "workload", "environment"))
        ),
        compute_per_second=comp_rate,
        finops_p95_latency_ms=p95_ms,
        memory_limit_mb=mem_mb,
        cpu_limit=cpu_lim,
        model_rates=rates or None,
        aws_region=str(env.get("AWS_DEFAULT_REGION", "us-east-1")),
        localstack_endpoint=str(env.get("FINOPS_LOCALSTACK_ENDPOINT", "http://localhost:4566")),
    )
    return _validate(settings)
