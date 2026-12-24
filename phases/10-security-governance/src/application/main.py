"""FastAPI entrypoint and dependency container for Phase 10 Security & Governance."""

import sys
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI

PHASE_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = PHASE_ROOT / "src"
REPO_ROOT = PHASE_ROOT.parents[1]
for path_entry in (
    str(SRC_ROOT),
    str(REPO_ROOT / "shared" / "src"),
    str(REPO_ROOT / "reference-app" / "src"),
):
    if path_entry not in sys.path:
        sys.path.insert(0, path_entry)

from config.settings import SecuritySettings, load_security_settings  # noqa: E402
from handlers.bedrock_guardrail import BedrockGuardrailClient  # noqa: E402
from handlers.secrets_adapter import SecretsAndKmsAdapter  # noqa: E402

from application.policy_service import PolicyService  # noqa: E402
from application.router import build_security_router  # noqa: E402


@dataclass
class SecurityContainer:
    """In-process container wiring Phase 10 policy, guardrail, and secret adapters."""

    settings: SecuritySettings
    secrets_adapter: SecretsAndKmsAdapter
    policy_service: PolicyService


def create_security_app(
    settings: SecuritySettings | None = None,
) -> FastAPI:
    """Build configured FastAPI application for 10-security-governance."""
    resolved = settings or load_security_settings()
    mode = "localstack" if resolved.backend_mode == "localstack" else "memory"
    secrets_adapter = SecretsAndKmsAdapter(
        kms_key_alias=resolved.kms_key_alias,
        secret_prefix=resolved.secret_prefix,
        backend_mode=mode,
        aws_region=resolved.aws_region,
        localstack_endpoint=resolved.localstack_endpoint,
    )
    bedrock_guardrail = (
        BedrockGuardrailClient(
            guardrail_id=resolved.bedrock_guardrail_id,
            guardrail_version=resolved.bedrock_guardrail_version,
            aws_region=resolved.aws_region,
        )
        if resolved.bedrock_guardrail_id
        else None
    )
    policy_service = PolicyService(
        settings=resolved,
        secrets_adapter=secrets_adapter,
        bedrock_guardrail=bedrock_guardrail,
    )

    app = FastAPI(
        title="Phase 10 — Security, AI Governance & Runtime Guardrails",
        version="0.10.0",
        description=(
            "Identity verification, RBAC policy evaluation, prompt/output guardrails, "
            "and scoped secret access."
        ),
    )
    app.state.container = SecurityContainer(
        settings=resolved,
        secrets_adapter=secrets_adapter,
        policy_service=policy_service,
    )

    @app.get(
        "/health",
        summary="Health check",
        description="Returns process health status and configured backend mode.",
    )
    async def health() -> dict[str, str]:
        return {
            "status": "healthy",
            "phase": resolved.phase_name,
            "backend_mode": mode,
            "bedrock_guardrail": "on" if bedrock_guardrail else "off",
        }

    @app.get(
        "/ready",
        summary="Readiness check",
        description="Reports ready unless policy_outage or secrets_outage is active (fail-closed).",
    )
    async def ready() -> dict[str, str]:
        c: SecurityContainer = app.state.container
        if c.policy_service.policy_outage or c.secrets_adapter.outage:
            return {"status": "degraded", "phase": resolved.phase_name}
        return {"status": "ready", "phase": resolved.phase_name}

    app.include_router(build_security_router())
    return app


app = create_security_app()
