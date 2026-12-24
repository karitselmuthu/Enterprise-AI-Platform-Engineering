"""Optional Amazon Bedrock Guardrails check that runs after the local phrase check."""

from dataclasses import dataclass
from typing import Any, Literal

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError


class GuardrailBackendUnavailableError(RuntimeError):
    """Raised when Bedrock Guardrails cannot return a verdict."""


@dataclass(frozen=True)
class GuardrailVerdict:
    """Outcome of one ApplyGuardrail call."""

    blocked: bool
    findings: list[str]
    text: str


def _blocked_findings(assessments: list[dict[str, Any]]) -> list[str]:
    """List every policy finding that Bedrock blocked, for example PROMPT_ATTACK."""
    found: set[str] = set()
    for assessment in assessments:
        for policy in assessment.values():
            if not isinstance(policy, dict):
                continue
            for items in policy.values():
                if not isinstance(items, list):
                    continue
                for item in items:
                    if isinstance(item, dict) and item.get("action") == "BLOCKED":
                        found.add(str(item.get("type") or item.get("name") or "BLOCKED"))
    return sorted(found)


class BedrockGuardrailClient:
    """Calls ApplyGuardrail with short timeouts so an outage fails quickly."""

    def __init__(
        self,
        *,
        guardrail_id: str,
        guardrail_version: str,
        aws_region: str,
        client: Any | None = None,
    ) -> None:
        self.guardrail_id = guardrail_id
        self.guardrail_version = guardrail_version
        self._client = client or boto3.client(
            "bedrock-runtime",
            region_name=aws_region,
            config=Config(connect_timeout=2, read_timeout=5, retries={"max_attempts": 2}),
        )

    def check(self, text: str, *, source: Literal["INPUT", "OUTPUT"]) -> GuardrailVerdict:
        """Return the verdict for one text, or raise if Bedrock gives none."""
        if not text.strip():
            return GuardrailVerdict(blocked=False, findings=[], text=text)
        try:
            resp = self._client.apply_guardrail(
                guardrailIdentifier=self.guardrail_id,
                guardrailVersion=self.guardrail_version,
                source=source,
                content=[{"text": {"text": text}}],
            )
        except (ClientError, BotoCoreError) as exc:
            raise GuardrailBackendUnavailableError(
                f"Bedrock guardrail check failed: {type(exc).__name__}"
            ) from exc

        if resp.get("action") != "GUARDRAIL_INTERVENED":
            return GuardrailVerdict(blocked=False, findings=[], text=text)

        findings = _blocked_findings(resp.get("assessments", []))
        masked = "".join(part.get("text", "") for part in resp.get("outputs", []))
        # An intervention that only masked text is not a block. Anything unclear is.
        blocked = bool(findings) or not masked or not _only_masked(resp.get("assessments", []))
        return GuardrailVerdict(blocked=blocked, findings=findings, text="" if blocked else masked)


def _only_masked(assessments: list[dict[str, Any]]) -> bool:
    """True when Bedrock reports masking of sensitive information."""
    for assessment in assessments:
        policy = assessment.get("sensitiveInformationPolicy", {})
        for items in (policy.get("piiEntities", []), policy.get("regexes", [])):
            if any(item.get("action") == "ANONYMIZED" for item in items):
                return True
    return False
