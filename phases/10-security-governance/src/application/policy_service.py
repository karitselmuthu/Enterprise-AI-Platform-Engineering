"""Core RBAC policy decision engine, secret governance, and zero-secret audit trail."""

import time
import uuid
from typing import Any

from config.settings import SecuritySettings
from handlers.audit_log import AuditTrail, AuditWriteError
from handlers.bedrock_guardrail import (
    BedrockGuardrailClient,
    GuardrailBackendUnavailableError,
)
from handlers.guardrails import inspect_input, sanitize_output
from handlers.secrets_adapter import SecretsAndKmsAdapter

from application.models import (
    GuardrailCheckResponse,
    InputGuardrailRequest,
    OutputGuardrailRequest,
    PolicyDecision,
    PolicyEvaluateRequest,
    SecretAccessRequest,
    SecretAccessResponse,
)


class PolicyEngineUnavailableError(RuntimeError):
    """Raised when the policy evaluation backend is toggled into outage."""


class PolicyService:
    """Enforces identity validation, RBAC allowlists, guardrails, and fail-closed outages."""

    def __init__(
        self,
        settings: SecuritySettings,
        secrets_adapter: SecretsAndKmsAdapter,
        bedrock_guardrail: BedrockGuardrailClient | None = None,
    ) -> None:
        self.settings = settings
        self.secrets_adapter = secrets_adapter
        self.policy_outage = False
        self.bedrock_guardrail = bedrock_guardrail
        self._audit = AuditTrail(settings.audit_log_path)

    def _record_audit(self, entry: dict[str, Any]) -> None:
        try:
            self._audit.record(entry)
        except AuditWriteError as exc:
            if self.settings.fail_closed_on_outage:
                raise PolicyEngineUnavailableError(
                    "Audit log unavailable, so no decision was issued (fail-closed)"
                ) from exc

    def _screen_input(self, text: str) -> tuple[bool, str, list[str]]:
        """Run the local check, then Bedrock Guardrails when one is configured."""
        safe, reason_code, matched = inspect_input(
            text,
            max_chars=self.settings.max_input_chars,
            injection_patterns=self.settings.injection_patterns,
        )
        if not safe or self.bedrock_guardrail is None:
            return safe, reason_code, matched
        try:
            verdict = self.bedrock_guardrail.check(text, source="INPUT")
        except GuardrailBackendUnavailableError as exc:
            if self.settings.fail_closed_on_outage:
                raise PolicyEngineUnavailableError(str(exc)) from exc
            return True, "INPUT_SAFE_LOCAL_CHECK_ONLY", []
        if verdict.blocked:
            return False, "BEDROCK_GUARDRAIL_BLOCKED", verdict.findings
        return True, reason_code, []

    def get_audit_logs(self) -> list[dict[str, Any]]:
        """Return sanitized recent security decisions."""
        return self._audit.recent()

    def _deny(
        self,
        req: PolicyEvaluateRequest,
        *,
        reason_code: str,
        correlation_id: str,
        start_ns: int,
        redacted_fields: list[str] | None = None,
    ) -> PolicyDecision:
        elapsed_ms = round((time.perf_counter_ns() - start_ns) / 1_000_000.0, 3)
        decision = PolicyDecision(
            decision_id=f"dec-{uuid.uuid4().hex[:10]}",
            allowed=False,
            effect="DENY",
            reason_code=reason_code,
            tenant_id=req.tenant_id,
            actor_id=req.actor_id,
            role=req.role,
            action=req.action,
            redacted_fields=redacted_fields or [],
            correlation_id=correlation_id,
            latency_ms=elapsed_ms,
        )
        self._record_audit(decision.model_dump())
        return decision

    def evaluate_policy(
        self,
        req: PolicyEvaluateRequest,
        *,
        header_correlation_id: str = "",
    ) -> PolicyDecision:
        """Evaluate identity, prompt safety, classification scope, tools, and secret boundaries."""
        start_ns = time.perf_counter_ns()
        if self.policy_outage and self.settings.fail_closed_on_outage:
            raise PolicyEngineUnavailableError(
                "Policy evaluation backend unavailable (fail-closed)"
            )

        corr_id = req.correlation_id or header_correlation_id or f"corr-{uuid.uuid4().hex[:8]}"
        if not req.tenant_id.strip() or not req.actor_id.strip():
            return self._deny(
                req, reason_code="MISSING_IDENTITY", correlation_id=corr_id, start_ns=start_ns
            )

        roles = self.settings.roles or {}
        role_policy = roles.get(req.role)
        if role_policy is None:
            return self._deny(
                req, reason_code="UNKNOWN_ROLE", correlation_id=corr_id, start_ns=start_ns
            )

        redacted_fields: list[str] = []
        if req.prompt_text is not None:
            safe_in, in_reason, _ = self._screen_input(req.prompt_text)
            if not safe_in:
                return self._deny(
                    req,
                    reason_code=in_reason,
                    correlation_id=corr_id,
                    start_ns=start_ns,
                )
            _, redacted_fields = sanitize_output(
                req.prompt_text,
                pii_redaction_enabled=self.settings.pii_redaction_enabled,
            )

        if req.data_classification not in role_policy.allowed_classifications:
            return self._deny(
                req,
                reason_code="CLASSIFICATION_DENIED",
                correlation_id=corr_id,
                start_ns=start_ns,
                redacted_fields=redacted_fields,
            )

        if req.action == "invoke_tool" or (req.tool_name is not None and req.tool_name != ""):
            if not req.tool_name or req.tool_name not in role_policy.allowed_tools:
                return self._deny(
                    req,
                    reason_code="TOOL_NOT_PERMITTED",
                    correlation_id=corr_id,
                    start_ns=start_ns,
                    redacted_fields=redacted_fields,
                )

        if req.action == "read_secret" or (req.secret_name is not None and req.secret_name != ""):
            valid_prefix = bool(
                req.secret_name and req.secret_name.startswith(self.settings.secret_prefix)
            )
            if not role_policy.can_read_secrets or not valid_prefix:
                return self._deny(
                    req,
                    reason_code="SECRET_ACCESS_DENIED",
                    correlation_id=corr_id,
                    start_ns=start_ns,
                    redacted_fields=redacted_fields,
                )

        elapsed_ms = round((time.perf_counter_ns() - start_ns) / 1_000_000.0, 3)
        decision = PolicyDecision(
            decision_id=f"dec-{uuid.uuid4().hex[:10]}",
            allowed=True,
            effect="ALLOW",
            reason_code="AUTHORIZED",
            tenant_id=req.tenant_id,
            actor_id=req.actor_id,
            role=req.role,
            action=req.action,
            redacted_fields=redacted_fields,
            allowed_tools=list(role_policy.allowed_tools),
            correlation_id=corr_id,
            latency_ms=elapsed_ms,
        )
        self._record_audit(decision.model_dump())
        return decision

    def check_input_guardrail(
        self,
        req: InputGuardrailRequest,
        *,
        header_correlation_id: str = "",
    ) -> GuardrailCheckResponse:
        """Screen untrusted prompt inputs against length caps and injection signatures."""
        if self.policy_outage and self.settings.fail_closed_on_outage:
            raise PolicyEngineUnavailableError("Guardrail engine unavailable (fail-closed)")
        corr_id = req.correlation_id or header_correlation_id or f"corr-{uuid.uuid4().hex[:8]}"
        safe, reason_code, matched = self._screen_input(req.text)
        resp = GuardrailCheckResponse(
            safe=safe,
            reason_code=reason_code,
            sanitized_text="" if not safe else req.text,
            matched_patterns=matched,
            redacted_fields=[],
            correlation_id=corr_id,
        )
        self._record_audit(
            {
                "event": "input_guardrail",
                "safe": safe,
                "reason_code": reason_code,
                "matched_count": len(matched),
                "correlation_id": corr_id,
            }
        )
        return resp

    def check_output_guardrail(
        self,
        req: OutputGuardrailRequest,
        *,
        header_correlation_id: str = "",
    ) -> GuardrailCheckResponse:
        """Sanitize PII and synthetic credentials out of downstream responses."""
        if self.policy_outage and self.settings.fail_closed_on_outage:
            raise PolicyEngineUnavailableError("Guardrail engine unavailable (fail-closed)")
        corr_id = req.correlation_id or header_correlation_id or f"corr-{uuid.uuid4().hex[:8]}"
        sanitized, redacted = sanitize_output(
            req.text,
            pii_redaction_enabled=self.settings.pii_redaction_enabled,
        )
        reason_code = "OUTPUT_REDACTED" if redacted else "OUTPUT_CLEAN"
        safe = True
        findings: list[str] = []
        if self.bedrock_guardrail is not None:
            try:
                verdict = self.bedrock_guardrail.check(sanitized, source="OUTPUT")
            except GuardrailBackendUnavailableError as exc:
                if self.settings.fail_closed_on_outage:
                    raise PolicyEngineUnavailableError(str(exc)) from exc
            else:
                safe, findings = not verdict.blocked, verdict.findings
                if verdict.blocked:
                    reason_code = "BEDROCK_GUARDRAIL_BLOCKED"
                elif verdict.text != sanitized:
                    reason_code = "OUTPUT_REDACTED"
                    redacted = [*redacted, "bedrock_masked"]
                sanitized = verdict.text
        resp = GuardrailCheckResponse(
            safe=safe,
            reason_code=reason_code,
            sanitized_text=sanitized,
            matched_patterns=findings,
            redacted_fields=redacted,
            correlation_id=corr_id,
        )
        self._record_audit(
            {
                "event": "output_guardrail",
                "safe": safe,
                "reason_code": reason_code,
                "redacted_fields": redacted,
                "correlation_id": corr_id,
            }
        )
        return resp

    def read_secret(
        self,
        req: SecretAccessRequest,
        *,
        header_correlation_id: str = "",
    ) -> SecretAccessResponse:
        """Verify secret RBAC policy and retrieve masked secret metadata via KMS boundary."""
        corr_id = req.correlation_id or header_correlation_id or f"corr-{uuid.uuid4().hex[:8]}"
        decision = self.evaluate_policy(
            PolicyEvaluateRequest(
                tenant_id=req.tenant_id,
                actor_id=req.actor_id,
                role=req.role,
                action="read_secret",
                data_classification=req.data_classification,
                secret_name=req.secret_name,
                correlation_id=corr_id,
            ),
            header_correlation_id=corr_id,
        )
        if not decision.allowed:
            raise PermissionError(decision.reason_code)

        masked, length, source = self.secrets_adapter.get_secret(req.secret_name)
        return SecretAccessResponse(
            allowed=True,
            secret_name=req.secret_name,
            masked_value=masked,
            secret_length=length,
            kms_key_alias=self.settings.kms_key_alias,
            backend_source=source,
            correlation_id=corr_id,
        )
