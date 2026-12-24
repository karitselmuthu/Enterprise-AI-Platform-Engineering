"""Golden test set: fixed questions with known right answers, run through the whole platform."""

import json
import math
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from platform_shared.logging import get_logger

from application.contracts import EvaluationReport
from application.evaluation import EvaluationGate

GOLDEN_SET_PATH = Path(__file__).resolve().parents[2] / "evals" / "golden-set.json"
DEFAULT_TEMPLATE = "{question}"
LOGGER = get_logger("15-ai-sdlc-integration.golden")


class GoldenSetError(ValueError):
    """Raised when the golden set file or a prompt template is invalid."""


@dataclass(frozen=True)
class GoldenCase:
    """One question and what a correct platform response must look like."""

    case_id: str
    category: str
    critical: bool
    request: dict[str, Any]
    status: str
    reason_code: str | None = None
    contains: tuple[str, ...] = ()
    excludes: tuple[str, ...] = ()

    def failure(self, response: Any) -> str | None:
        """Return why the response is wrong, or None when it is right."""
        if response.status != self.status:
            return f"status {response.status} ({response.reason_code}), expected {self.status}"
        if self.reason_code and response.reason_code != self.reason_code:
            return f"reason {response.reason_code}, expected {self.reason_code}"
        output = response.sanitized_output.lower()
        missing = [text for text in self.contains if text.lower() not in output]
        if missing:
            return f"answer is missing {missing}"
        # The forbidden text can be personal data, so it is not repeated in reports.
        if any(text.lower() in output for text in self.excludes):
            return "answer contains text it must not contain"
        return None


@dataclass
class GoldenRun:
    """Results of the whole set for one version."""

    version_tag: str
    failures: dict[str, str] = field(default_factory=dict)
    passed: set[str] = field(default_factory=set)
    latencies_ms: list[float] = field(default_factory=list)


def load_golden_cases(path: Path = GOLDEN_SET_PATH) -> list[GoldenCase]:
    """Load and check the golden set file."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))["cases"]
        cases = [
            GoldenCase(
                case_id=item["id"],
                category=item["category"],
                critical=bool(item["critical"]),
                request=item["request"],
                status=item["expect"]["status"],
                reason_code=item["expect"].get("reason_code"),
                contains=tuple(item["expect"].get("contains", [])),
                excludes=tuple(item["expect"].get("excludes", [])),
            )
            for item in raw
        ]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        raise GoldenSetError(f"Invalid golden set {path.name}: {exc!r}") from exc
    if not cases:
        raise GoldenSetError("Golden set is empty")
    if len({case.case_id for case in cases}) != len(cases):
        raise GoldenSetError("Golden set case ids must be unique")
    return cases


class GoldenEvaluator:
    """Runs the golden set for a candidate and compares it with the active version."""

    def __init__(self, *, execute: Callable[[dict[str, Any]], Any], cases: list[GoldenCase]):
        self._execute = execute
        self.cases = cases
        self._runs: dict[str, GoldenRun] = {}

    def run(self, version_tag: str, prompt_template: Any = None) -> GoldenRun:
        """Run every case with the given prompt template."""
        template = DEFAULT_TEMPLATE if prompt_template is None else prompt_template
        if not isinstance(template, str) or "{question}" not in template:
            raise GoldenSetError("prompt_template must be text containing {question}")
        result = GoldenRun(version_tag=version_tag)
        for case in self.cases:
            fields = dict(case.request)
            if "prompt_text" in fields:
                fields["prompt_text"] = template.replace("{question}", fields["prompt_text"])
            response = self._execute(fields)
            result.latencies_ms.append(response.latency_ms)
            reason = case.failure(response)
            if reason is None:
                result.passed.add(case.case_id)
            else:
                result.failures[case.case_id] = reason
        self._runs[version_tag] = result
        return result

    def metrics(self, result: GoldenRun) -> dict[str, float]:
        """Turn a run into the three numbers that the evaluation gate checks."""
        grounded = [case for case in self.cases if case.category == "grounded"]
        grounded_ok = sum(case.case_id in result.passed for case in grounded)
        ordered = sorted(result.latencies_ms)
        return {
            "eval_score": round(len(result.passed) / len(self.cases), 4),
            "groundedness": round(grounded_ok / len(grounded), 4) if grounded else 0.0,
            "latency_ms": ordered[math.ceil(0.95 * len(ordered)) - 1],
        }

    def evaluate(
        self,
        *,
        gate: EvaluationGate,
        version_tag: str,
        active_version: str,
        prompt_template: Any = None,
    ) -> EvaluationReport:
        """Judge a candidate on thresholds, critical cases, and the active version's results."""
        try:
            # The first candidate has nothing to compare with until the active version has run.
            active = self._runs.get(active_version) or self.run(active_version)
            candidate = self.run(version_tag, prompt_template)
        except GoldenSetError as exc:
            LOGGER.warning(f"Golden run rejected: {exc}")
            return EvaluationReport(
                decision="ERROR", passed=False, reason_code="EVAL_INVALID_PROMPT_TEMPLATE"
            )
        except Exception as exc:  # noqa: BLE001 - any crash must block promotion
            LOGGER.error(f"Golden run crashed: {type(exc).__name__}")
            return EvaluationReport(
                decision="ERROR", passed=False, reason_code="EVAL_GOLDEN_RUN_FAILED"
            )

        report = gate.evaluate(self.metrics(candidate))
        report.cases_total = len(self.cases)
        report.cases_passed = len(candidate.passed)
        report.failed_cases = dict(candidate.failures)
        report.regressed_cases = sorted(active.passed - candidate.passed)
        report.compared_with = active_version
        critical_ok = not any(c.critical and c.case_id in candidate.failures for c in self.cases)
        report.threshold_checks["critical_cases_ok"] = critical_ok
        report.threshold_checks["no_regression_ok"] = not report.regressed_cases
        if not critical_ok:
            self._block(report, "EVAL_CRITICAL_CASE_FAILED")
        elif report.passed and report.regressed_cases:
            self._block(report, "EVAL_REGRESSION_VS_ACTIVE")
        return report

    @staticmethod
    def _block(report: EvaluationReport, reason_code: str) -> None:
        report.passed = False
        report.decision = "FAIL"
        report.reason_code = reason_code
