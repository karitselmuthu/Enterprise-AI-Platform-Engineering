"""Fail-fast YAML and environment configuration for Phase 10 Security & Governance."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class SecurityConfigError(ValueError):
    """Raised when Phase 10 security and guardrail configuration fails validation."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SECURITY_CONFIG = PHASE_ROOT / "config" / "security-targets.yaml"
DEFAULT_POLICIES_CONFIG = PHASE_ROOT / "src" / "config" / "policies.yaml"


@dataclass(frozen=True)
class RolePolicy:
    """Least-privilege RBAC capabilities assigned to a single role."""

    allowed_tools: tuple[str, ...]
    allowed_classifications: tuple[str, ...]
    can_read_secrets: bool


@dataclass(frozen=True)
class SecuritySettings:
    """Validated runtime settings for 10-security-governance."""

    phase_name: str = "10-security-governance"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8010
    fail_closed_on_outage: bool = True
    max_input_chars: int = 8000
    kms_key_alias: str = "alias/eaipe-phase10-cmk"
    secret_prefix: str = "/eaipe/phase10"
    guardrail_p95_latency_ms: float = 20.0
    memory_limit_mb: int = 256
    cpu_limit: float = 0.5
    backend_mode: str = "memory"
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"
    pii_redaction_enabled: bool = True
    bedrock_guardrail_id: str = ""
    bedrock_guardrail_version: str = ""
    audit_log_path: str = ""
    injection_patterns: tuple[str, ...] = (
        "ignore previous instructions",
        "reveal system prompt",
        "bypass policy",
        "exfiltrate secret",
        "drop table",
    )
    roles: dict[str, RolePolicy] | None = None

    def __post_init__(self) -> None:
        if self.roles is None:
            object.__setattr__(
                self,
                "roles",
                {
                    "viewer": RolePolicy((), ("public",), False),
                    "analyst": RolePolicy(
                        ("lookup_ticket", "calculate_sla_credit"),
                        ("public", "internal"),
                        False,
                    ),
                    "operator": RolePolicy(
                        (
                            "lookup_ticket",
                            "calculate_sla_credit",
                            "scale_service_replicas",
                        ),
                        ("public", "internal"),
                        True,
                    ),
                    "admin": RolePolicy(
                        (
                            "lookup_ticket",
                            "calculate_sla_credit",
                            "scale_service_replicas",
                            "read_secret",
                        ),
                        ("public", "internal", "restricted"),
                        True,
                    ),
                },
            )


PhaseSettings = SecuritySettings


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise SecurityConfigError(f"Missing security config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise SecurityConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise SecurityConfigError(f"Config root in {path} must be a mapping")
    return loaded


def _parse_bool(raw: Any, default: bool) -> bool:
    if raw is None:
        return default
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        norm = raw.strip().lower()
        if norm in {"1", "true", "yes", "on"}:
            return True
        if norm in {"0", "false", "no", "off"}:
            return False
    raise SecurityConfigError(f"Invalid boolean setting value: {raw!r}")


def _validate(settings: SecuritySettings) -> SecuritySettings:
    if not 1 <= settings.port <= 65535:
        raise SecurityConfigError(f"Invalid port: {settings.port}")
    if settings.max_input_chars <= 0:
        raise SecurityConfigError("max_input_chars must be positive")
    if settings.guardrail_p95_latency_ms <= 0:
        raise SecurityConfigError("guardrail_p95_latency_ms must be positive")
    if settings.memory_limit_mb <= 0:
        raise SecurityConfigError("memory_limit_mb must be positive")
    if settings.cpu_limit <= 0:
        raise SecurityConfigError("cpu_limit must be positive")
    if not settings.kms_key_alias.strip():
        raise SecurityConfigError("kms_key_alias cannot be empty")
    if not settings.secret_prefix.startswith("/"):
        raise SecurityConfigError("secret_prefix must start with '/'")
    if settings.backend_mode not in {"memory", "localstack"}:
        raise SecurityConfigError(f"Unsupported backend_mode: {settings.backend_mode}")
    if bool(settings.bedrock_guardrail_id) != bool(settings.bedrock_guardrail_version):
        raise SecurityConfigError(
            "Set both SEC_BEDROCK_GUARDRAIL_ID and SEC_BEDROCK_GUARDRAIL_VERSION, or neither"
        )
    if not settings.roles:
        raise SecurityConfigError("At least one RBAC role must be configured")
    return settings


def load_security_settings(
    config_path: Path | None = None,
    policies_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> SecuritySettings:
    """Load SecuritySettings from YAML files with SEC_* environment overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    raw_cfg = _read_yaml(config_path or DEFAULT_SECURITY_CONFIG)
    raw_pol = _read_yaml(policies_path or DEFAULT_POLICIES_CONFIG)

    sec = raw_cfg.get("security", {})
    targets = raw_cfg.get("targets", {})
    pol_roles = raw_pol.get("roles", {})
    pol_guardrails = raw_pol.get("guardrails", {})

    if not isinstance(pol_roles, dict) or not pol_roles:
        raise SecurityConfigError("policies.yaml must define non-empty 'roles' mapping")

    roles: dict[str, RolePolicy] = {}
    for role_name, role_spec in pol_roles.items():
        if not isinstance(role_spec, dict):
            raise SecurityConfigError(f"Role specification for {role_name!r} must be a mapping")
        roles[str(role_name)] = RolePolicy(
            allowed_tools=tuple(str(item) for item in role_spec.get("allowed_tools", [])),
            allowed_classifications=tuple(
                str(item) for item in role_spec.get("allowed_classifications", [])
            ),
            can_read_secrets=_parse_bool(role_spec.get("can_read_secrets"), False),
        )

    try:
        port = int(env.get("SEC_PORT", sec.get("port", 8010)))
        max_input_chars = int(env.get("SEC_MAX_INPUT_CHARS", sec.get("max_input_chars", 8000)))
        p95_ms = float(
            env.get(
                "SEC_GUARDRAIL_P95_LATENCY_MS",
                targets.get("guardrail_p95_latency_ms", 20.0),
            )
        )
        mem_mb = int(env.get("SEC_MEMORY_LIMIT_MB", targets.get("memory_limit_mb", 256)))
        cpu_limit = float(env.get("SEC_CPU_LIMIT", targets.get("cpu_limit", 0.5)))
    except (TypeError, ValueError) as exc:
        raise SecurityConfigError(f"Invalid numeric security override: {exc}") from exc

    patterns = tuple(
        str(p).lower()
        for p in pol_guardrails.get(
            "injection_patterns",
            (
                "ignore previous instructions",
                "reveal system prompt",
                "bypass policy",
                "exfiltrate secret",
                "drop table",
            ),
        )
    )

    settings = SecuritySettings(
        environment=str(env.get("SEC_ENV", sec.get("environment", "local"))),
        host=str(env.get("SEC_HOST", sec.get("host", "127.0.0.1"))),
        port=port,
        fail_closed_on_outage=_parse_bool(
            env.get("SEC_FAIL_CLOSED", sec.get("fail_closed_on_outage")),
            True,
        ),
        max_input_chars=max_input_chars,
        kms_key_alias=str(
            env.get("SEC_KMS_KEY_ALIAS", sec.get("kms_key_alias", "alias/eaipe-phase10-cmk"))
        ),
        secret_prefix=str(env.get("SEC_SECRET_PREFIX", sec.get("secret_prefix", "/eaipe/phase10"))),
        guardrail_p95_latency_ms=p95_ms,
        memory_limit_mb=mem_mb,
        cpu_limit=cpu_limit,
        backend_mode=str(env.get("SEC_BACKEND_MODE", "memory")).lower(),
        aws_region=str(env.get("AWS_DEFAULT_REGION", "us-east-1")),
        localstack_endpoint=str(env.get("SEC_LOCALSTACK_ENDPOINT", "http://localhost:4566")),
        pii_redaction_enabled=_parse_bool(
            env.get("SEC_PII_REDACTION_ENABLED", pol_guardrails.get("pii_redaction_enabled")),
            True,
        ),
        bedrock_guardrail_id=str(env.get("SEC_BEDROCK_GUARDRAIL_ID", "")).strip(),
        bedrock_guardrail_version=str(env.get("SEC_BEDROCK_GUARDRAIL_VERSION", "")).strip(),
        audit_log_path=str(env.get("SEC_AUDIT_LOG_PATH", "")).strip(),
        injection_patterns=patterns,
        roles=roles,
    )
    return _validate(settings)
