"""Auditable candidate promotion manager enforcing evaluation & recovery guarantees."""

from application.contracts import EvaluationReport, PromotionRecord
from application.rollback import RollbackManager
from application.state import CandidateStateStore, InvalidStateTransitionError


class PromotionBlockedError(ValueError):
    """Raised when a candidate is not eligible for promotion."""


class PromotionManager:
    """Controls active version promotion and invokes rollback on promotion failure."""

    def __init__(
        self,
        state_store: CandidateStateStore,
        rollback_manager: RollbackManager,
        initial_version: str = "cand-baseline-v1.0.0",
    ) -> None:
        self.state_store = state_store
        self.rollback_manager = rollback_manager
        self.active_version = initial_version
        self.version_history: list[str] = [initial_version]
        self.audit_log: list[PromotionRecord] = []

    def promote(
        self,
        *,
        run_id: str,
        candidate_id: str,
        version_tag: str,
        eval_report: EvaluationReport | None,
        approved_by: str = "release-approver-01",
        simulate_promotion_failure: bool = False,
        simulate_rollback_failure: bool = False,
    ) -> PromotionRecord:
        """Promote only an approved candidate; recover to previous version if promotion fails."""
        entry = self.state_store.get(run_id)
        if entry.state != "approved" or eval_report is None or not eval_report.passed:
            raise InvalidStateTransitionError(
                f"PROMOTION_BLOCKED: candidate '{candidate_id}' is in state '{entry.state}'"
            )

        previous = self.active_version
        if simulate_promotion_failure:
            self.state_store.transition(run_id, "promoted", reason_code="PROMOTION_ATTEMPTED")
            rb = self.rollback_manager.rollback(
                active_version=version_tag,
                version_history=self.version_history,
                candidate_id=candidate_id,
                target_version=previous,
                reason="PROMOTION_FAILED",
                simulate_failure=simulate_rollback_failure,
            )
            rb.reason_code = "PROMOTION_FAILED_ROLLED_BACK"
            self.active_version = rb.active_version
            self.state_store.transition(
                run_id, "rolled_back", reason_code="PROMOTION_FAILED_ROLLED_BACK"
            )
            self.audit_log.append(rb)
            return rb

        self.state_store.transition(run_id, "promoted", reason_code="PROMOTION_SUCCEEDED")
        self.active_version = version_tag
        if version_tag not in self.version_history:
            self.version_history.append(version_tag)
        record = PromotionRecord(
            candidate_id=candidate_id,
            version_tag=version_tag,
            decision="PROMOTED",
            active_version=version_tag,
            previous_version=previous,
            approved_by=approved_by,
            rolled_back=False,
            reason_code="PROMOTION_SUCCEEDED",
        )
        self.audit_log.append(record)
        return record

    def manual_rollback(
        self,
        *,
        run_id: str | None = None,
        candidate_id: str = "system",
        target_version: str | None = None,
        reason: str = "Manual operator rollback",
        simulate_rollback_failure: bool = False,
    ) -> PromotionRecord:
        """Roll back active version manually to target or previous known-good candidate."""
        rb = self.rollback_manager.rollback(
            active_version=self.active_version,
            version_history=self.version_history,
            candidate_id=candidate_id,
            target_version=target_version,
            reason=reason,
            simulate_failure=simulate_rollback_failure,
        )
        self.active_version = rb.active_version
        if run_id:
            entry = self.state_store.get(run_id)
            if entry.state == "promoted":
                self.state_store.transition(run_id, "rolled_back", reason_code="MANUAL_ROLLBACK")
        self.audit_log.append(rb)
        return rb
