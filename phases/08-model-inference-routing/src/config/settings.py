"""Fail-fast YAML and environment configuration for Phase 08 Model Inference & Routing."""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


class InferenceConfigError(ValueError):
    """Raised when Phase 08 inference or routing configuration fails validation."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TARGETS_CONFIG = PHASE_ROOT / "config" / "inference-targets.yaml"
DEFAULT_ROUTING_CONFIG = PHASE_ROOT / "config" / "routing-policy.yaml"


@dataclass(frozen=True)
class ModelSpec:
    """Metadata, limits, pricing, and pinned version of a configured model."""

    model_id: str
    version: str
    provider: str
    max_tokens_limit: int
    timeout_ms: float
    simulated_latency_ms: float
    input_cost_per_1k_usd: float
    output_cost_per_1k_usd: float
    enabled: bool = True
    bedrock_model_id: str | None = None


@dataclass(frozen=True)
class RouteRule:
    """Primary model selection and ordered fallback chain for a task class."""

    task_class: str
    primary: str
    fallback_chain: tuple[str, ...] = ()


@dataclass(frozen=True)
class InferenceSettings:
    """Validated runtime settings and routing policy for 08-model-inference-routing."""

    phase_name: str = "08-model-inference-routing"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8008
    provider_backend: str = "mock"
    default_max_tokens: int = 512
    tenant_budget_limit_usd: float = 0.25
    allow_fallback_default: bool = True
    request_timeout_ms: float = 300.0
    redact_prompt_in_logs: bool = True
    router_p95_latency_ms: float = 35.0
    memory_limit_mb: int = 256
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"
    bedrock_model_map: dict[str, str] = field(default_factory=dict)
    models: dict[str, ModelSpec] = field(default_factory=dict)
    routes: dict[str, RouteRule] = field(default_factory=dict)


PhaseSettings = InferenceSettings


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise InferenceConfigError(f"Missing config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise InferenceConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise InferenceConfigError(f"Config root in {path} must be a mapping")
    return loaded


def _parse_bool(raw: Any, field_name: str) -> bool:
    if isinstance(raw, bool):
        return raw
    text = str(raw).strip().lower()
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    raise InferenceConfigError(f"Invalid boolean for {field_name}: {raw!r}")


def _load_routing_policy(path: Path) -> tuple[dict[str, ModelSpec], dict[str, RouteRule]]:
    raw = _read_yaml(path)
    models_raw = raw.get("models", {})
    routes_raw = raw.get("routes", {})
    if not isinstance(models_raw, dict) or not models_raw:
        raise InferenceConfigError("routing-policy.yaml must define non-empty models")
    if not isinstance(routes_raw, dict) or not routes_raw:
        raise InferenceConfigError("routing-policy.yaml must define non-empty routes")

    models: dict[str, ModelSpec] = {}
    for mid, m in models_raw.items():
        if int(m["max_tokens_limit"]) <= 0 or float(m["timeout_ms"]) <= 0:
            raise InferenceConfigError(f"Invalid token or timeout limit for model {mid}")
        models[mid] = ModelSpec(
            model_id=mid,
            version=str(m["version"]),
            provider=str(m["provider"]),
            max_tokens_limit=int(m["max_tokens_limit"]),
            timeout_ms=float(m["timeout_ms"]),
            simulated_latency_ms=float(m.get("simulated_latency_ms", 5.0)),
            input_cost_per_1k_usd=float(m["input_cost_per_1k_usd"]),
            output_cost_per_1k_usd=float(m["output_cost_per_1k_usd"]),
            enabled=bool(m.get("enabled", True)),
            bedrock_model_id=str(m["bedrock_model_id"]) if m.get("bedrock_model_id") else None,
        )

    routes: dict[str, RouteRule] = {}
    for tc, r in routes_raw.items():
        primary = str(r["primary"])
        fallbacks = tuple(str(fb) for fb in r.get("fallback_chain", []))
        if primary not in models:
            raise InferenceConfigError(f"Route {tc} references unknown primary model {primary}")
        for fb in fallbacks:
            if fb not in models:
                raise InferenceConfigError(f"Route {tc} references unknown fallback model {fb}")
        routes[tc] = RouteRule(task_class=tc, primary=primary, fallback_chain=fallbacks)

    return models, routes


def _validate(settings: InferenceSettings) -> InferenceSettings:
    if not 1 <= settings.port <= 65535:
        raise InferenceConfigError(f"Invalid port: {settings.port}")
    if settings.provider_backend not in {"mock", "bedrock"}:
        raise InferenceConfigError(f"Unsupported provider_backend: {settings.provider_backend}")
    if settings.default_max_tokens <= 0:
        raise InferenceConfigError("default_max_tokens must be positive")
    if settings.tenant_budget_limit_usd <= 0.0:
        raise InferenceConfigError("tenant_budget_limit_usd must be positive")
    if settings.request_timeout_ms <= 0.0:
        raise InferenceConfigError("request_timeout_ms must be positive")
    if settings.memory_limit_mb <= 0:
        raise InferenceConfigError("memory_limit_mb must be positive")
    return settings


def load_inference_settings(
    targets_path: Path | None = None,
    routing_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> InferenceSettings:
    """Load InferenceSettings and RoutingPolicy with INF_* environment overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    raw = _read_yaml(targets_path or DEFAULT_TARGETS_CONFIG)
    inf = raw.get("inference", {})
    targets = raw.get("targets", {})
    models, routes = _load_routing_policy(routing_path or DEFAULT_ROUTING_CONFIG)

    try:
        port = int(env.get("INF_PORT", inf.get("port", 8008)))
        max_tok = int(env.get("INF_DEFAULT_MAX_TOKENS", inf.get("default_max_tokens", 512)))
        budget = float(
            env.get("INF_TENANT_BUDGET_USD", inf.get("tenant_budget_limit_usd", 0.25))
        )
        timeout_ms = float(env.get("INF_REQUEST_TIMEOUT_MS", inf.get("request_timeout_ms", 300.0)))
        p95_target = float(
            env.get("INF_P95_LATENCY_MS", targets.get("router_p95_latency_ms", 35.0))
        )
        mem_mb = int(env.get("INF_MEMORY_LIMIT_MB", targets.get("memory_limit_mb", 256)))
    except (TypeError, ValueError) as exc:
        raise InferenceConfigError(f"Invalid numeric inference override: {exc}") from exc

    allow_fb = _parse_bool(
        env.get("INF_ALLOW_FALLBACK", inf.get("allow_fallback_default", True)),
        "INF_ALLOW_FALLBACK",
    )
    redact = _parse_bool(
        env.get("INF_REDACT_PROMPT_LOGS", inf.get("redact_prompt_in_logs", True)),
        "INF_REDACT_PROMPT_LOGS",
    )

    bedrock_model_map: dict[str, str] = {}
    raw_map = env.get("INF_BEDROCK_MODEL_MAP", "").strip()
    if raw_map:
        try:
            loaded_map = json.loads(raw_map)
        except json.JSONDecodeError as exc:
            raise InferenceConfigError(f"Invalid JSON in INF_BEDROCK_MODEL_MAP: {exc}") from exc
        if not isinstance(loaded_map, dict):
            raise InferenceConfigError("INF_BEDROCK_MODEL_MAP must decode to a JSON object")
        bedrock_model_map.update({str(k): str(v) for k, v in loaded_map.items() if str(v).strip()})
    for env_key, logical_id in (
        ("INF_BEDROCK_FAST_LITE_ID", "fast-lite"),
        ("INF_BEDROCK_BALANCED_STD_ID", "balanced-std"),
        ("INF_BEDROCK_REASONING_PRO_ID", "reasoning-pro"),
    ):
        val = env.get(env_key, "").strip()
        if val:
            bedrock_model_map[logical_id] = val

    settings = InferenceSettings(
        environment=env.get("PLATFORM_ENV", inf.get("environment", "local")),
        host=env.get("INF_HOST", inf.get("host", "127.0.0.1")),
        port=port,
        provider_backend=str(
            env.get("INF_PROVIDER_BACKEND", inf.get("provider_backend", "mock"))
        ).lower(),
        default_max_tokens=max_tok,
        tenant_budget_limit_usd=budget,
        allow_fallback_default=allow_fb,
        request_timeout_ms=timeout_ms,
        redact_prompt_in_logs=redact,
        router_p95_latency_ms=p95_target,
        memory_limit_mb=mem_mb,
        aws_region=env.get("AWS_DEFAULT_REGION", "us-east-1"),
        localstack_endpoint=env.get("LOCALSTACK_ENDPOINT", "http://localhost:4566"),
        bedrock_model_map=bedrock_model_map,
        models=models,
        routes=routes,
    )
    return _validate(settings)
