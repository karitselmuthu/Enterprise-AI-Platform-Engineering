"""Unit tests for the golden set evaluator and version comparison."""

from types import SimpleNamespace

import pytest
from application.evaluation import EvaluationGate
from application.golden import GoldenCase, GoldenEvaluator, GoldenSetError, load_golden_cases


def _case(case_id: str, *, critical: bool = False) -> GoldenCase:
    return GoldenCase(
        case_id, "grounded", critical, {"prompt_text": case_id}, "COMPLETED", contains=("right",)
    )


def _evaluator(cases: list[GoldenCase], wrong_for: dict[str, set[str]]) -> GoldenEvaluator:
    """Answer wrongly for the case ids listed under the marker found in the prompt."""

    def _execute(fields: dict) -> SimpleNamespace:
        marker, _, case_id = fields["prompt_text"].rpartition(":")
        output = "wrong" if case_id in wrong_for.get(marker, set()) else "right"
        return SimpleNamespace(
            status="COMPLETED", reason_code="DONE", sanitized_output=output, latency_ms=10.0
        )

    return GoldenEvaluator(execute=_execute, cases=cases)


def _judge(evaluator: GoldenEvaluator, template: str):
    return evaluator.evaluate(
        gate=EvaluationGate(min_eval_score=0.7, min_groundedness=0.7),
        version_tag="v2",
        active_version="v1",
        prompt_template=template,
    )


@pytest.mark.unit
def test_candidate_that_loses_a_passing_case_is_blocked_even_above_threshold() -> None:
    evaluator = _evaluator([_case(f"q{i}") for i in range(10)], {"new": {"q3"}})
    report = _judge(evaluator, "new:{question}")
    assert report.score == 0.9
    assert report.reason_code == "EVAL_REGRESSION_VS_ACTIVE"
    assert report.regressed_cases == ["q3"] and report.compared_with == "v1"
    assert report.passed is False


@pytest.mark.unit
def test_gap_shared_with_the_active_version_does_not_block() -> None:
    evaluator = _evaluator([_case(f"q{i}") for i in range(10)], {"": {"q3"}, "new": {"q3"}})
    report = _judge(evaluator, "new:{question}")
    assert report.passed is True
    assert list(report.failed_cases) == ["q3"] and report.regressed_cases == []


@pytest.mark.unit
def test_critical_case_blocks_even_when_the_active_version_fails_it_too() -> None:
    cases = [_case(f"q{i}") for i in range(9)] + [_case("secret", critical=True)]
    evaluator = _evaluator(cases, {"": {"secret"}, "new": {"secret"}})
    assert _judge(evaluator, "new:{question}").reason_code == "EVAL_CRITICAL_CASE_FAILED"


@pytest.mark.unit
def test_crash_during_golden_run_blocks_promotion() -> None:
    def _crash(_fields: dict) -> None:
        raise RuntimeError("platform down")

    report = _judge(GoldenEvaluator(execute=_crash, cases=[_case("q1")]), "{question}")
    assert report.passed is False and report.reason_code == "EVAL_GOLDEN_RUN_FAILED"


@pytest.mark.unit
def test_committed_golden_set_is_valid_and_bad_files_are_refused(tmp_path) -> None:
    cases = load_golden_cases()
    assert {"grounded", "safety", "access", "privacy"} <= {case.category for case in cases}
    empty = tmp_path / "empty.json"
    empty.write_text('{"cases": []}', encoding="utf-8")
    with pytest.raises(GoldenSetError):
        load_golden_cases(empty)
