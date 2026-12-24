"""Platform-side candidate build -> artifact -> evaluation -> promotion pipeline."""

import uuid

from handlers.localstack_clients import (
    AccessDeniedError,
    BuildTimeoutError,
    LocalPlatformAdapter,
    StorageUnavailableError,
)

from application.artifacts import ArtifactStore, ImmutableArtifactError, MalformedArtifactError
from application.contracts import (
    BuildStatus,
    CandidateRunRecord,
    CandidateSubmissionRequest,
    EvaluationReport,
    PromoteCandidateRequest,
    PromotionDecision,
    PromotionRecord,
    RollbackRequest,
)
from application.evaluation import EvaluationGate
from application.golden import GoldenEvaluator
from application.promotion import PromotionManager
from application.rollback import RollbackManager
from application.state import CandidateStateStore


class CandidatePipeline:
    """Executes receive -> build -> artifact -> evaluate -> promote/rollback safely."""

    def __init__(
        self,
        *,
        adapter: LocalPlatformAdapter,
        state_store: CandidateStateStore,
        artifacts: ArtifactStore,
        evaluator: EvaluationGate,
        golden: GoldenEvaluator,
        promoter: PromotionManager,
        rollback_mgr: RollbackManager,
    ) -> None:
        self.adapter = adapter
        self.state_store = state_store
        self.artifacts = artifacts
        self.evaluator = evaluator
        self.golden = golden
        self.promoter = promoter
        self.rollback_mgr = rollback_mgr
        self._records: dict[str, CandidateRunRecord] = {}

    def submit_and_run(self, req: CandidateSubmissionRequest) -> CandidateRunRecord:
        """Process a candidate across build, artifact storage, eval, and promotion."""
        corr_id = req.correlation_id or f"corr-cand-{uuid.uuid4().hex[:8]}"
        run_id = f"run-{uuid.uuid4().hex[:8]}"
        self.state_store.register_submission(
            run_id=run_id, candidate_id=req.candidate_id, idempotency_key=req.idempotency_key
        )
        self.adapter.emit_log(
            run_id=run_id,
            candidate_id=req.candidate_id,
            correlation_id=corr_id,
            state="submitted",
            reason_code="CANDIDATE_SUBMITTED",
        )

        # Step 3: Build candidate
        self.state_store.transition(run_id, "building", reason_code="BUILD_STARTED")
        build_status: BuildStatus = "PENDING"
        evidence: dict[str, str] = {}
        try:
            build = self.adapter.start_build(
                candidate_id=req.candidate_id,
                prompt_version=req.prompt_version,
                model_version=req.model_version,
                simulate_timeout=req.simulate_build_timeout,
                simulate_access_denied=req.simulate_access_denied,
            )
            build_status = build.status
            evidence["build_log_stream"] = build.log_stream
        except BuildTimeoutError:
            return self._fail_run(run_id, req, corr_id, "TIMED_OUT", "BUILD_TIMEOUT", evidence)
        except AccessDeniedError:
            return self._fail_run(run_id, req, corr_id, "FAILED", "ACCESS_DENIED", evidence)

        # Step 4: Store immutable artifact & verify SHA-256
        try:
            manifest = self.artifacts.store_manifest(
                candidate_id=req.candidate_id,
                prompt_version=req.prompt_version,
                model_version=req.model_version,
                build_id=build.build_id,
                payload=req.artifact_payload,
                simulate_malformed=req.simulate_malformed_artifact,
                simulate_storage_unavailable=req.simulate_storage_unavailable,
                simulate_access_denied=req.simulate_access_denied,
            )
            self.artifacts.verify_integrity(manifest.manifest_id)
            evidence["artifact_s3_uri"] = manifest.s3_uri
            evidence["evaluation_evidence_uri"] = manifest.evaluation_evidence_uri
        except (MalformedArtifactError, ImmutableArtifactError):
            return self._fail_run(
                run_id, req, corr_id, build_status, "MALFORMED_ARTIFACT", evidence
            )
        except StorageUnavailableError:
            return self._fail_run(
                run_id, req, corr_id, build_status, "STORAGE_UNAVAILABLE", evidence
            )
        except AccessDeniedError:
            return self._fail_run(run_id, req, corr_id, build_status, "ACCESS_DENIED", evidence)

        # Step 5: Evaluate candidate against explicit thresholds
        self.state_store.transition(run_id, "evaluating", reason_code="EVAL_STARTED")
        # The platform measures the candidate itself; callers cannot supply scores.
        eval_report: EvaluationReport = self.golden.evaluate(
            gate=self.evaluator,
            version_tag=f"{req.candidate_id}@{req.prompt_version}",
            active_version=self.promoter.active_version,
            prompt_template=req.artifact_payload.get("prompt_template"),
        )
        if not eval_report.passed:
            self.state_store.transition(run_id, "rejected", reason_code=eval_report.reason_code)
            self.adapter.emit_log(
                run_id=run_id,
                candidate_id=req.candidate_id,
                correlation_id=corr_id,
                state="rejected",
                reason_code=eval_report.reason_code,
            )
            rec = CandidateRunRecord(
                run_id=run_id,
                candidate_id=req.candidate_id,
                correlation_id=corr_id,
                prompt_version=req.prompt_version,
                model_version=req.model_version,
                state="rejected",
                build_status=build_status,
                evaluation_result=eval_report,
                promotion_decision="BLOCKED",
                active_version=self.promoter.active_version,
                evidence_links=evidence,
                manifest=manifest,
                reason_code=eval_report.reason_code,
            )
            self._records[req.candidate_id] = rec
            return rec

        self.state_store.transition(run_id, "approved", reason_code=eval_report.reason_code)
        promotion_decision: PromotionDecision = "APPROVED"
        reason_code = "EVAL_PASSED"

        # Step 6: Optional immediate promotion + rollback on failure
        if req.auto_promote:
            promo = self.promoter.promote(
                run_id=run_id,
                candidate_id=req.candidate_id,
                version_tag=f"{req.candidate_id}@{req.prompt_version}",
                eval_report=eval_report,
                simulate_promotion_failure=req.simulate_promotion_failure,
            )
            promotion_decision = promo.decision
            reason_code = promo.reason_code

        final_state = self.state_store.get(run_id).state
        self.adapter.emit_log(
            run_id=run_id,
            candidate_id=req.candidate_id,
            correlation_id=corr_id,
            state=final_state,
            reason_code=reason_code,
        )
        rec = CandidateRunRecord(
            run_id=run_id,
            candidate_id=req.candidate_id,
            correlation_id=corr_id,
            prompt_version=req.prompt_version,
            model_version=req.model_version,
            state=final_state,
            build_status=build_status,
            evaluation_result=eval_report,
            promotion_decision=promotion_decision,
            active_version=self.promoter.active_version,
            evidence_links=evidence,
            manifest=manifest,
            reason_code=reason_code,
        )
        self._records[req.candidate_id] = rec
        return rec

    def promote_candidate(self, req: PromoteCandidateRequest) -> PromotionRecord:
        """Promote an approved candidate with explicit approval metadata."""
        corr_id = req.correlation_id or f"corr-promo-{uuid.uuid4().hex[:8]}"
        entry = self.state_store.get_by_candidate(req.candidate_id)
        if not entry or req.candidate_id not in self._records:
            raise KeyError(f"Unknown candidate: {req.candidate_id}")
        rec = self._records[req.candidate_id]
        promo = self.promoter.promote(
            run_id=entry.run_id,
            candidate_id=req.candidate_id,
            version_tag=f"{req.candidate_id}@{rec.prompt_version}",
            eval_report=rec.evaluation_result,
            approved_by=req.approved_by,
            simulate_promotion_failure=req.simulate_promotion_failure,
        )
        rec.state = self.state_store.get(entry.run_id).state
        rec.promotion_decision = promo.decision
        rec.active_version = promo.active_version
        rec.reason_code = promo.reason_code
        self.adapter.emit_log(
            run_id=entry.run_id,
            candidate_id=req.candidate_id,
            correlation_id=corr_id,
            state=rec.state,
            reason_code=promo.reason_code,
        )
        return promo

    def rollback_release(self, req: RollbackRequest) -> PromotionRecord:
        """Roll back active version manually to previous known-good version."""
        corr_id = req.correlation_id or f"corr-rb-{uuid.uuid4().hex[:8]}"
        active_entry = None
        for rec in self._records.values():
            if f"{rec.candidate_id}@{rec.prompt_version}" == self.promoter.active_version:
                active_entry = self.state_store.get_by_candidate(rec.candidate_id)
                break
        promo = self.promoter.manual_rollback(
            run_id=active_entry.run_id if active_entry else None,
            candidate_id=active_entry.candidate_id if active_entry else "system",
            target_version=req.target_version,
            reason=req.reason,
            simulate_rollback_failure=req.simulate_rollback_failure,
        )
        self.adapter.emit_log(
            run_id=active_entry.run_id if active_entry else "run-rollback",
            candidate_id=promo.candidate_id,
            correlation_id=corr_id,
            state="rolled_back",
            reason_code=promo.reason_code,
        )
        return promo

    def get_candidate(self, candidate_id: str) -> CandidateRunRecord:
        if candidate_id not in self._records:
            raise KeyError(f"Unknown candidate: {candidate_id}")
        return self._records[candidate_id]

    def _fail_run(
        self,
        run_id: str,
        req: CandidateSubmissionRequest,
        corr_id: str,
        build_status: BuildStatus,
        reason_code: str,
        evidence: dict[str, str],
    ) -> CandidateRunRecord:
        self.state_store.transition(run_id, "failed", reason_code=reason_code)
        self.adapter.emit_log(
            run_id=run_id,
            candidate_id=req.candidate_id,
            correlation_id=corr_id,
            state="failed",
            reason_code=reason_code,
        )
        rec = CandidateRunRecord(
            run_id=run_id,
            candidate_id=req.candidate_id,
            correlation_id=corr_id,
            prompt_version=req.prompt_version,
            model_version=req.model_version,
            state="failed",
            build_status=build_status,
            evaluation_result=None,
            promotion_decision="BLOCKED",
            active_version=self.promoter.active_version,
            evidence_links=evidence,
            manifest=None,
            reason_code=reason_code,
        )
        self._records[req.candidate_id] = rec
        return rec
