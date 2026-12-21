"""Fail-fast YAML and environment configuration for Phase 12 Reliability & DR."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class ReliabilityConfigError(ValueError):
    """Raised when Phase 12 reliability configuration fails validation."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REL_CONFIG = PHASE_ROOT / "config" / "reliability-targets.yaml"


@dataclass(frozen=True)
class ReliabilitySettings:
    """Validated runtime settings for 12-reliability-disaster-recovery."""

    phase_name: str = "12-reliability-disaster-recovery"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8012
    primary_region: str = "us-east-1"
    secondary_region: str = "us-west-2"
    failover_threshold: int = 2
    backup_bucket: str = "eaipe-phase12-dr-backups"
    state_table: str = "eaipe-phase12-dr-state"
    rto_seconds: float = 5.0
    rpo_seconds: float = 1.0
    probe_p95_latency_ms: float = 15.0
    memory_limit_mb: int = 256
    cpu_limit: float = 0.5
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"


PhaseSettings = ReliabilitySettings


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ReliabilityConfigError(f"Missing reliability config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ReliabilityConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise ReliabilityConfigError(f"Config root in {path} must be a mapping")
    return loaded


def _validate(s: ReliabilitySettings) -> ReliabilitySettings:
    if not 1 <= s.port <= 65535:
        raise ReliabilityConfigError(f"Invalid port: {s.port}")
    if s.failover_threshold <= 0:
        raise ReliabilityConfigError("failover_threshold must be positive")
    if s.rto_seconds <= 0 or s.rpo_seconds <= 0:
        raise ReliabilityConfigError("RTO and RPO targets must be positive")
    if s.primary_region == s.secondary_region:
        raise ReliabilityConfigError("primary_region and secondary_region must differ")
    return s


def load_reliability_settings(
    config_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> ReliabilitySettings:
    """Load ReliabilitySettings from YAML with DR_* environment overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    raw = _read_yaml(config_path or DEFAULT_REL_CONFIG)
    rel = raw.get("reliability", {})
    targets = raw.get("targets", {})

    try:
        port = int(env.get("DR_PORT", rel.get("port", 8012)))
        thresh = int(env.get("DR_FAILOVER_THRESHOLD", rel.get("failover_threshold", 2)))
        rto_s = float(env.get("DR_RTO_SECONDS", targets.get("rto_seconds", 5.0)))
        rpo_s = float(env.get("DR_RPO_SECONDS", targets.get("rpo_seconds", 1.0)))
        p95_ms = float(env.get("DR_PROBE_P95_MS", targets.get("probe_p95_latency_ms", 15.0)))
        mem_mb = int(env.get("DR_MEMORY_LIMIT_MB", targets.get("memory_limit_mb", 256)))
        cpu_lim = float(env.get("DR_CPU_LIMIT", targets.get("cpu_limit", 0.5)))
    except (TypeError, ValueError) as exc:
        raise ReliabilityConfigError(f"Invalid numeric reliability override: {exc}") from exc

    settings = ReliabilitySettings(
        environment=str(env.get("DR_ENV", rel.get("environment", "local"))),
        host=str(env.get("DR_HOST", rel.get("host", "127.0.0.1"))),
        port=port,
        primary_region=str(env.get("DR_PRIMARY_REGION", rel.get("primary_region", "us-east-1"))),
        secondary_region=str(
            env.get("DR_SECONDARY_REGION", rel.get("secondary_region", "us-west-2"))
        ),
        failover_threshold=thresh,
        backup_bucket=str(
            env.get("DR_BACKUP_BUCKET", rel.get("backup_bucket", "eaipe-phase12-dr-backups"))
        ),
        state_table=str(
            env.get("DR_STATE_TABLE", rel.get("state_table", "eaipe-phase12-dr-state"))
        ),
        rto_seconds=rto_s,
        rpo_seconds=rpo_s,
        probe_p95_latency_ms=p95_ms,
        memory_limit_mb=mem_mb,
        cpu_limit=cpu_lim,
        aws_region=str(env.get("AWS_DEFAULT_REGION", "us-east-1")),
        localstack_endpoint=str(env.get("DR_LOCALSTACK_ENDPOINT", "http://localhost:4566")),
    )
    return _validate(settings)
