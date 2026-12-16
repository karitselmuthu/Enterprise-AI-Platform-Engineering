"""Environment and YAML configuration loader for Phase 01 API Gateway."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


class ConfigurationError(ValueError):
    """Raised when Phase 01 gateway configuration is invalid or unsafe."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GATEWAY_CONFIG = PHASE_ROOT / "config" / "gateway.yaml"
DEFAULT_PERF_CONFIG = PHASE_ROOT / "config" / "performance-targets.yaml"


@dataclass(frozen=True)
class GatewaySettings:
    """Validated runtime settings for Phase 01 API Gateway."""

    phase_name: str = "01-api-gateway-ingress"
    environment: str = "local"
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"
    max_payload_bytes: int = 65536
    backend_timeout_seconds: float = 1.0
    failover_enabled: bool = True
    fail_open_on_logging_error: bool = True
    jwt_issuer: str = "enterprise-ai-platform"
    jwt_audience: str = "enterprise-service-requests"
    jwt_algorithm: str = "HS256"
    jwt_secret: str = "local-dev-only-jwt-secret-change-in-sandbox-32b"
    rate_limit_enabled: bool = True
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60
    log_level: str = "INFO"
    redact_keys: tuple[str, ...] = (
        "authorization",
        "token",
        "password",
        "secret",
        "api_key",
        "credentials",
    )
    route_permissions: dict[str, tuple[str, ...]] = field(default_factory=dict)
    category_roles: dict[str, tuple[str, ...]] = field(default_factory=dict)
    p95_latency_ms: float = 200.0
    min_throughput_rps: float = 50.0


def _read_yaml(path: Path) -> dict[str, Any]:
    """Read a YAML file into a dictionary, raising ConfigurationError on bad syntax."""
    if not path.exists():
        raise ConfigurationError(f"Missing configuration file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ConfigurationError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise ConfigurationError(f"Configuration root in {path} must be a mapping")
    return loaded


def _validate_settings(settings: GatewaySettings) -> GatewaySettings:
    """Validate critical safety and numeric invariants (FI-011)."""
    if settings.max_payload_bytes <= 0:
        raise ConfigurationError("max_payload_bytes must be positive")
    if settings.backend_timeout_seconds <= 0:
        raise ConfigurationError("backend_timeout_seconds must be positive")
    if settings.rate_limit_requests <= 0:
        raise ConfigurationError("rate_limit_requests must be positive")
    if settings.rate_limit_window_seconds <= 0:
        raise ConfigurationError("rate_limit_window_seconds must be positive")
    if len(settings.jwt_secret) < 16:
        raise ConfigurationError("jwt_secret must be at least 16 characters")
    if settings.jwt_algorithm not in {"HS256", "HS384", "HS512"}:
        raise ConfigurationError(f"Unsupported jwt_algorithm: {settings.jwt_algorithm}")
    return settings


def load_settings(
    gateway_config_path: Path | None = None,
    perf_config_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> GatewaySettings:
    """Load GatewaySettings from YAML files with environment variable overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    gw_raw = _read_yaml(gateway_config_path or DEFAULT_GATEWAY_CONFIG)
    perf_raw = _read_yaml(perf_config_path or DEFAULT_PERF_CONFIG)

    gateway = gw_raw.get("gateway", {})
    auth = gw_raw.get("auth", {})
    rate = gw_raw.get("rate_limit", {})
    authz = gw_raw.get("authorization", {})
    logging_cfg = gw_raw.get("logging", {})
    perf = perf_raw.get("performance", {})

    secret_env_var = auth.get("secret_env_var", "GATEWAY_JWT_SECRET")
    jwt_secret = env.get(secret_env_var) or auth.get(
        "default_secret", "local-dev-only-jwt-secret-change-in-sandbox-32b"
    )

    try:
        max_payload = int(
            env.get("GATEWAY_MAX_PAYLOAD_BYTES", gateway.get("max_payload_bytes", 65536))
        )
        timeout_sec = float(
            env.get("GATEWAY_BACKEND_TIMEOUT_SECONDS", gateway.get("backend_timeout_seconds", 1.0))
        )
        rate_requests = int(
            env.get("GATEWAY_RATE_LIMIT_REQUESTS", rate.get("requests_per_window", 60))
        )
        rate_window = int(
            env.get("GATEWAY_RATE_LIMIT_WINDOW_SECONDS", rate.get("window_seconds", 60))
        )
    except (TypeError, ValueError) as exc:
        raise ConfigurationError(f"Invalid numeric configuration override: {exc}") from exc

    route_perms = {
        k: tuple(v) for k, v in authz.get("route_permissions", {}).items()
    }
    cat_roles = {k: tuple(v) for k, v in authz.get("category_roles", {}).items()}

    settings = GatewaySettings(
        environment=env.get("PLATFORM_ENV", gateway.get("environment", "local")),
        aws_region=env.get("AWS_DEFAULT_REGION", "us-east-1"),
        localstack_endpoint=env.get("LOCALSTACK_ENDPOINT", "http://localhost:4566"),
        max_payload_bytes=max_payload,
        backend_timeout_seconds=timeout_sec,
        failover_enabled=str(
            env.get("GATEWAY_FAILOVER_ENABLED", gateway.get("failover_enabled", True))
        ).lower()
        == "true",
        fail_open_on_logging_error=bool(gateway.get("fail_open_on_logging_error", True)),
        jwt_issuer=auth.get("issuer", "enterprise-ai-platform"),
        jwt_audience=auth.get("audience", "enterprise-service-requests"),
        jwt_algorithm=auth.get("algorithm", "HS256"),
        jwt_secret=jwt_secret,
        rate_limit_enabled=str(
            env.get("GATEWAY_RATE_LIMIT_ENABLED", rate.get("enabled", True))
        ).lower()
        == "true",
        rate_limit_requests=rate_requests,
        rate_limit_window_seconds=rate_window,
        log_level=env.get("LOG_LEVEL", logging_cfg.get("level", "INFO")),
        redact_keys=tuple(k.lower() for k in logging_cfg.get("redact_keys", ())),
        route_permissions=route_perms,
        category_roles=cat_roles,
        p95_latency_ms=float(perf.get("p95_latency_ms", 200.0)),
        min_throughput_rps=float(perf.get("min_throughput_rps", 50.0)),
    )
    return _validate_settings(settings)


# Backward-compatible alias used in scaffold smoke tests
PhaseSettings = GatewaySettings
