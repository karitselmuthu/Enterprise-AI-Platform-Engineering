"""Unit tests for Phase 15 candidate run & promotion state machine (Step 2)."""

import pytest
from application.state import (
    CandidateStateStore,
    DuplicateCandidateError,
    InvalidStateTransitionError,
)


@pytest.mark.unit
def test_valid_state_lifecycle_approved_and_promoted() -> None:
    store = CandidateStateStore()
    entry = store.register_submission(
        run_id="run-001", candidate_id="cand-1", idempotency_key="idem-1"
    )
    assert entry.state == "submitted"
    store.transition("run-001", "building", reason_code="BUILD_STARTED")
    store.transition("run-001", "evaluating", reason_code="EVAL_STARTED")
    store.transition("run-001", "approved", reason_code="EVAL_PASSED")
    store.transition("run-001", "promoted", reason_code="PROMOTION_SUCCEEDED")
    store.transition("run-001", "rolled_back", reason_code="ROLLED_BACK")
    assert store.get("run-001").state == "rolled_back"
    assert [step[0] for step in store.get("run-001").history] == [
        "submitted",
        "building",
        "evaluating",
        "approved",
        "promoted",
        "rolled_back",
    ]


@pytest.mark.unit
def test_promotion_cannot_happen_before_approval_or_after_rejection() -> None:
    store = CandidateStateStore()
    store.register_submission(run_id="run-002", candidate_id="cand-2", idempotency_key="idem-2")

    with pytest.raises(InvalidStateTransitionError, match="INVALID_STATE_TRANSITION"):
        store.transition("run-002", "promoted", reason_code="PREMATURE_PROMOTE")

    store.transition("run-002", "building", reason_code="BUILD_STARTED")
    store.transition("run-002", "evaluating", reason_code="EVAL_STARTED")
    store.transition("run-002", "rejected", reason_code="EVAL_FAILED")

    with pytest.raises(InvalidStateTransitionError, match="INVALID_STATE_TRANSITION"):
        store.transition("run-002", "promoted", reason_code="REJECTED_PROMOTE")


@pytest.mark.unit
def test_duplicate_candidate_or_idempotency_key_rejected() -> None:
    store = CandidateStateStore()
    store.register_submission(run_id="run-003", candidate_id="cand-3", idempotency_key="idem-3")

    with pytest.raises(DuplicateCandidateError, match="DUPLICATE_REQUEST"):
        store.register_submission(run_id="run-004", candidate_id="cand-4", idempotency_key="idem-3")

    with pytest.raises(DuplicateCandidateError, match="DUPLICATE_CANDIDATE"):
        store.register_submission(run_id="run-005", candidate_id="cand-3", idempotency_key="idem-5")
