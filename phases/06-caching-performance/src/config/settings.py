"""Fail-fast YAML and environment configuration for Phase 06 Caching & Performance."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class CacheConfigError(ValueError):
    """Raised when Phase 06 cache configuration is invalid."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CACHE_CONFIG = PHASE_ROOT / "config" / "performance-targets.yaml"


@dataclass(frozen=True)
class CacheSettings:
    """Validated runtime settings for 06-caching-performance."""

    phase_name: str = "06-caching-performance"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8006
    enabled: bool = True
    backend: str = "memory-lru"
    max_entries: int = 256
    default_ttl_seconds: float = 60.0
    max_ttl_seconds: float = 86400.0
    origin_delay_ms: float = 15.0
    singleflight_enabled: bool = True
    fail_open_on_cache_error: bool = True
    redact_keys: tuple[str, ...] = ("token", "secret", "password", "api_key")
    cached_p95_latency_ms: float = 5.0
    min_speedup_factor: float = 3.0
    min_hit_rate: float = 0.80
    memory_limit_mb: int = 256
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"


PhaseSettings = CacheSettings


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise CacheConfigError(f"Missing cache config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise CacheConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise CacheConfigError(f"Cache config root in {path} must be a mapping")
    return loaded


def _parse_bool(raw: Any, field: str) -> bool:
    if isinstance(raw, bool):
        return raw
    text = str(raw).strip().lower()
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    raise CacheConfigError(f"Invalid boolean value for {field}: {raw!r}")


def _validate(settings: CacheSettings) -> CacheSettings:
    if not 1 <= settings.port <= 65535:
        raise CacheConfigError(f"Invalid port: {settings.port}")
    if settings.backend not in {"memory-lru", "redis-mock"}:
        raise CacheConfigError(f"Unsupported cache backend: {settings.backend}")
    if settings.max_entries <= 0:
        raise CacheConfigError("max_entries must be positive")
    if settings.default_ttl_seconds <= 0:
        raise CacheConfigError("default_ttl_seconds must be positive")
    if settings.max_ttl_seconds < settings.default_ttl_seconds:
        raise CacheConfigError("max_ttl_seconds must be >= default_ttl_seconds")
    if settings.origin_delay_ms < 0:
        raise CacheConfigError("origin_delay_ms cannot be negative")
    if not 0.0 <= settings.min_hit_rate <= 1.0:
        raise CacheConfigError("min_hit_rate must be between 0.0 and 1.0")
    if settings.memory_limit_mb <= 0:
        raise CacheConfigError("memory_limit_mb must be positive")
    return settings


def load_cache_settings(
    config_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> CacheSettings:
    """Load CacheSettings from YAML with CACHE_* environment overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    raw = _read_yaml(config_path or DEFAULT_CACHE_CONFIG)
    ca = raw.get("cache", {})
    targets = raw.get("targets", {})

    try:
        port = int(env.get("CACHE_PORT", ca.get("port", 8006)))
        max_entries = int(env.get("CACHE_MAX_ENTRIES", ca.get("max_entries", 256)))
        default_ttl = float(
            env.get("CACHE_DEFAULT_TTL_SECONDS", ca.get("default_ttl_seconds", 60.0))
        )
        max_ttl = float(env.get("CACHE_MAX_TTL_SECONDS", ca.get("max_ttl_seconds", 86400.0)))
        origin_ms = float(env.get("CACHE_ORIGIN_DELAY_MS", ca.get("origin_delay_ms", 15.0)))
        p95_target = float(
            env.get("CACHE_P95_LATENCY_MS", targets.get("cached_p95_latency_ms", 5.0))
        )
        min_speedup = float(
            env.get("CACHE_MIN_SPEEDUP_FACTOR", targets.get("min_speedup_factor", 3.0))
        )
        min_hit = float(env.get("CACHE_MIN_HIT_RATE", targets.get("min_hit_rate", 0.80)))
        mem_mb = int(env.get("CACHE_MEMORY_LIMIT_MB", targets.get("memory_limit_mb", 256)))
    except (TypeError, ValueError) as exc:
        raise CacheConfigError(f"Invalid numeric cache override: {exc}") from exc

    enabled = _parse_bool(env.get("CACHE_ENABLED", ca.get("enabled", True)), "CACHE_ENABLED")
    singleflight = _parse_bool(
        env.get("CACHE_SINGLEFLIGHT_ENABLED", ca.get("singleflight_enabled", True)),
        "CACHE_SINGLEFLIGHT_ENABLED",
    )
    fail_open = _parse_bool(
        env.get("CACHE_FAIL_OPEN", ca.get("fail_open_on_cache_error", True)),
        "CACHE_FAIL_OPEN",
    )
    redact_raw = ca.get("redact_keys", ["token", "secret", "password", "api_key"])
    redact_keys = tuple(str(k).lower() for k in redact_raw)

    settings = CacheSettings(
        environment=env.get("PLATFORM_ENV", ca.get("environment", "local")),
        host=env.get("CACHE_HOST", ca.get("host", "127.0.0.1")),
        port=port,
        enabled=enabled,
        backend=str(env.get("CACHE_BACKEND", ca.get("backend", "memory-lru"))).lower(),
        max_entries=max_entries,
        default_ttl_seconds=default_ttl,
        max_ttl_seconds=max_ttl,
        origin_delay_ms=origin_ms,
        singleflight_enabled=singleflight,
        fail_open_on_cache_error=fail_open,
        redact_keys=redact_keys,
        cached_p95_latency_ms=p95_target,
        min_speedup_factor=min_speedup,
        min_hit_rate=min_hit,
        memory_limit_mb=mem_mb,
        aws_region=env.get("AWS_DEFAULT_REGION", "us-east-1"),
        localstack_endpoint=env.get("LOCALSTACK_ENDPOINT", "http://localhost:4566"),
    )
    return _validate(settings)
