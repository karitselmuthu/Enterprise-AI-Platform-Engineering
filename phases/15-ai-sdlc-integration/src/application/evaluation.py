"""Deterministic evaluation gate enforcing metric presence, format, and thresholds."""

import math
from typing import Any

from application.contracts import EvaluationReport


class EvaluationGate:
    """Evaluates synthetic candidate metrics cleanly without live Ollama calls."""

    def __init__(
        self,
        *,
        min_eval_score: float = 0.70,
        min_groundedness: float = 0.75,
        max_latency_ms: float = 350.0,
    ) -> None:
        self.min_eval_score = min_eval_score
        self.min_groundedness = min_groundedness
        self.max_latency_ms = max_latency_ms

    @staticmethod
    def _is_valid_number(value: Any) -> bool:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        return math.isfinite(float(value))

    def evaluate(self, metrics: dict[str, Any] | None) -> EvaluationReport:
        """Validate pass, fail, missing metric, malformed result, and boundary thresholds."""
        if not isinstance(metrics, dict) or not metrics:
            return EvaluationReport(
                decision="FAIL",
                passed=False,
                reason_code="EVAL_MISSING_METRIC",
            )

        required = ("eval_score", "groundedness", "latency_ms")
        missing = [field for field in required if field not in metrics or metrics[field] is None]
        if missing:
            return EvaluationReport(
                decision="FAIL",
                passed=False,
                reason_code=f"EVAL_MISSING_METRIC:{','.join(missing)}",
            )

        raw_score = metrics["eval_score"]
        raw_ground = metrics["groundedness"]
        raw_latency = metrics["latency_ms"]
        if not (
            self._is_valid_number(raw_score)
            and self._is_valid_number(raw_ground)
            and self._is_valid_number(raw_latency)
        ):
            return EvaluationReport(
                decision="ERROR",
                passed=False,
                reason_code="EVAL_MALFORMED_RESULT",
            )

        score = float(raw_score)
        groundedness = float(raw_ground)
        latency_ms = float(raw_latency)
        if not (0.0 <= score <= 1.0) or not (0.0 <= groundedness <= 1.0) or latency_ms <= 0.0:
            return EvaluationReport(
                decision="ERROR",
                passed=False,
                score=score if 0.0 <= score <= 1.0 else 0.0,
                groundedness=groundedness if 0.0 <= groundedness <= 1.0 else 0.0,
                latency_ms=latency_ms if latency_ms > 0.0 else 0.0,
                reason_code="EVAL_MALFORMED_RESULT",
            )

        checks = {
            "score_ok": score >= self.min_eval_score,
            "groundedness_ok": groundedness >= self.min_groundedness,
            "latency_ok": latency_ms <= self.max_latency_ms,
        }
        passed = all(checks.values())
        return EvaluationReport(
            decision="PASS" if passed else "FAIL",
            passed=passed,
            score=score,
            latency_ms=latency_ms,
            groundedness=groundedness,
            reason_code="EVAL_PASSED" if passed else "EVAL_THRESHOLD_FAILED",
            threshold_checks=checks,
        )
