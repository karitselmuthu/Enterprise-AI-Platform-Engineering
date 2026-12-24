"""Unit tests for CandidatePipeline and EvaluationGate thresholds (Steps 3 & 5)."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from application.artifacts import ArtifactStore
from application.contracts import CandidateSubmissionRequest, PromoteCandidateRequest
from application.evaluation import EvaluationGate
from application.golden import GoldenCase, GoldenEvaluator
from application.pipeline import CandidatePipeline
from application.promotion import PromotionManager
from application.rollback import RollbackManager
from application.state import CandidateStateStore
from handlers.localstack_clients import LocalPlatformAdapter

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


CASE = GoldenCase("q1", "grounded", False, {"prompt_text": "Hi"}, "COMPLETED", contains=("ok",))


def _always_right(_fields: dict) -> SimpleNamespace:
    return SimpleNamespace(
        status="COMPLETED", reason_code="DONE", sanitized_output="ok", latency_ms=10.0
    )


def _make_pipeline() -> CandidatePipeline:
    adapter = LocalPlatformAdapter(use_localstack=False)
    store = CandidateStateStore()
    artifacts = ArtifactStore(adapter=adapter)
    evaluator = EvaluationGate(min_eval_score=0.70, min_groundedness=0.75, max_latency_ms=350.0)
    rb = RollbackManager()
    promoter = PromotionManager(state_store=store, rollback_manager=rb)
    return CandidatePipeline(
        adapter=adapter,
        state_store=store,
        artifacts=artifacts,
        evaluator=evaluator,
        golden=GoldenEvaluator(execute=_always_right, cases=[CASE]),
        promoter=promoter,
        rollback_mgr=rb,
    )


@pytest.mark.unit
def test_pipeline_runs_build_artifact_eval_and_explicit_promote() -> None:
    pipe = _make_pipeline()
    raw = json.loads((FIXTURES / "synthetic" / "candidate.json").read_text(encoding="utf-8"))
    rec = pipe.submit_and_run(CandidateSubmissionRequest(**raw))
    assert rec.state == "approved"
    assert rec.build_status == "SUCCEEDED"
    assert rec.evaluation_result is not None and rec.evaluation_result.passed is True
    assert rec.manifest is not None and len(rec.manifest.sha256_checksum) == 64
    assert rec.promotion_decision == "APPROVED"

    promo = pipe.promote_candidate(
        PromoteCandidateRequest(candidate_id=rec.candidate_id, approved_by="release-lead")
    )
    assert promo.decision == "PROMOTED"
    assert promo.active_version == "cand-v1-5-0@prompt-v1.5"
    assert promo.previous_version == "cand-baseline-v1.0.0"


@pytest.mark.unit
def test_evaluation_gate_pass_fail_missing_malformed_and_boundary() -> None:
    gate = EvaluationGate(min_eval_score=0.70, min_groundedness=0.75, max_latency_ms=350.0)
    valid = json.loads((FIXTURES / "valid" / "eval-cases.json").read_text(encoding="utf-8"))
    invalid = json.loads((FIXTURES / "invalid" / "eval-cases.json").read_text(encoding="utf-8"))

    assert gate.evaluate(valid["pass"]).decision == "PASS"
    assert gate.evaluate(valid["boundary_exact"]).passed is True

    below = gate.evaluate(invalid["below_threshold"])
    assert below.passed is False and below.reason_code == "EVAL_THRESHOLD_FAILED"

    missing = gate.evaluate(invalid["missing_metric"])
    assert missing.passed is False and "EVAL_MISSING_METRIC" in missing.reason_code

    malformed = gate.evaluate(invalid["malformed_score_string"])
    assert malformed.decision == "ERROR" and malformed.reason_code == "EVAL_MALFORMED_RESULT"

    oob = gate.evaluate(invalid["malformed_out_of_range"])
    assert oob.decision == "ERROR" and oob.reason_code == "EVAL_MALFORMED_RESULT"
