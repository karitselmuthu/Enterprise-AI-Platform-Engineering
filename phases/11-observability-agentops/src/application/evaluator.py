"""Deterministic evaluation harness and prompt-version regression detection."""

import uuid
from collections import deque

from config.settings import ObservabilitySettings
from handlers.redactor import sanitize_text

from application.models import EvaluationRequest, EvaluationResult, ReviewCase


class UnknownPromptVersionError(KeyError):
    """Raised when evaluation references an unregistered prompt version."""


class EvaluationService:
    """Evaluates AI response quality, prompt version lineage, and regression gates."""

    def __init__(self, settings: ObservabilitySettings) -> None:
        self.settings = settings
        self.registered_versions: set[str] = set(settings.active_prompt_versions)
        self.results: deque[EvaluationResult] = deque(maxlen=1000)
        self.regression_count = 0
        self.review_queue: deque[ReviewCase] = deque(maxlen=200)

    def register_prompt_version(self, version: str) -> list[str]:
        """Add a prompt version to the active LLMOps registry."""
        cleaned = version.strip()
        if not cleaned:
            raise ValueError("Prompt version cannot be blank")
        self.registered_versions.add(cleaned)
        return sorted(self.registered_versions)

    def evaluate(self, req: EvaluationRequest) -> EvaluationResult:
        """Score output quality and flag regressions below min_eval_score."""
        if req.prompt_version not in self.registered_versions:
            raise UnknownPromptVersionError(f"Unregistered prompt_version: {req.prompt_version}")

        score = 1.0
        reasons: list[str] = []

        if len(req.answer_text.strip()) < 15:
            score -= 0.35
            reasons.append("ANSWER_TOO_SHORT")
        if not req.grounded:
            score -= 0.25
            reasons.append("UNGROUNDED_OUTPUT")
        if req.latency_ms > self.settings.max_eval_latency_ms:
            score -= 0.25
            reasons.append("LATENCY_TARGET_EXCEEDED")
        if req.status != "OK":
            score -= 0.30
            reasons.append(f"EXECUTION_STATUS_{req.status}")

        clamped = round(max(0.0, min(1.0, score)), 3)
        passed = clamped >= self.settings.min_eval_score
        regression = not passed
        if regression:
            self.regression_count += 1
        if not reasons:
            reasons.append("QUALITY_GATE_PASSED")

        result = EvaluationResult(
            eval_id=f"eval-{uuid.uuid4().hex[:10]}",
            correlation_id=req.correlation_id,
            prompt_version=req.prompt_version,
            eval_score=clamped,
            passed=passed,
            regression_detected=regression,
            reasons=reasons,
        )
        self.results.append(result)
        if regression:
            self.review_queue.append(
                ReviewCase(
                    eval_id=result.eval_id,
                    correlation_id=req.correlation_id,
                    prompt_version=req.prompt_version,
                    question=sanitize_text(req.question_text),
                    answer=sanitize_text(req.answer_text),
                    reasons=reasons,
                )
            )
        return result
