"""FastAPI routes for Phase 15 AI SDLC Integration (Gate F)."""

from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response

from application.contracts import (
    CandidateRunRecord,
    CandidateSubmissionRequest,
    PromoteCandidateRequest,
    PromotionRecord,
    RollbackRequest,
)
from application.models import (
    SdlcExecuteRequest,
    SdlcExecuteResponse,
    SdlcIncidentReviewRequest,
    SdlcIncidentReviewResponse,
    SdlcStatusResponse,
    SdlcTriageRequest,
    SdlcTriageResponse,
    ToggleSdlcFaultRequest,
)
from application.rollback import RollbackFailedError
from application.state import DuplicateCandidateError, InvalidStateTransitionError


def build_sdlc_router() -> APIRouter:
    """Create FastAPI router exposing Gate F AI SDLC endpoints."""
    router = APIRouter()

    @router.post(
        "/sdlc/triage/run",
        response_model=SdlcTriageResponse,
        summary="Run Work Intake triage (import -> readiness -> ordering.py prioritize -> scope)",
        description=(
            "Authenticates via Phase 01, guards untrusted issue payloads via Phase 10, "
            "computes register SHA-256, applies code-owned ordering.py invariants, and "
            "persists state in Phase 04."
        ),
    )
    async def run_triage(
        payload: SdlcTriageRequest, request: Request, response: Response
    ) -> SdlcTriageResponse:
        res = request.app.state.container.orchestrator.run_triage(payload)
        response.headers["X-Correlation-Id"] = res.correlation_id
        return res

    @router.post(
        "/sdlc/pipeline/execute",
        response_model=SdlcExecuteResponse,
        summary="Execute closed-loop Gate F AI SDLC pipeline across Phases 01-14",
        description=(
            "Runs triage -> architect (07 RAG / 08 Inf) -> coder (09 Tools) -> "
            "qa (10/11 Eval Gate) -> release (13 FinOps Gate / Approval / 03/05 / 12 DR) "
            "-> sre readiness."
        ),
    )
    async def execute_pipeline(
        payload: SdlcExecuteRequest, request: Request, response: Response
    ) -> SdlcExecuteResponse:
        res = request.app.state.container.orchestrator.execute_pipeline(payload)
        response.headers["X-Correlation-Id"] = res.correlation_id
        return res

    @router.post(
        "/sdlc/sre/incident-review",
        response_model=SdlcIncidentReviewResponse,
        summary="Emit SRE incident follow-up back into triage --sre-review",
        description=(
            "Publishes an idempotent sre.followup.created event (05) and feeds a follow-up "
            "lacking acceptance criteria into triage, holding it at Needs detail first."
        ),
    )
    async def sre_incident_review(
        payload: SdlcIncidentReviewRequest, request: Request, response: Response
    ) -> SdlcIncidentReviewResponse:
        res = request.app.state.container.orchestrator.record_sre_incident_review(payload)
        response.headers["X-Correlation-Id"] = res.correlation_id
        return res

    @router.get(
        "/sdlc/status",
        response_model=SdlcStatusResponse,
        summary="Inspect Gate F SDLC health, eval faults, DR region, telemetry, and FinOps summary",
        description=(
            "Read-only operational view across all 13 composed platform layers and Gate F flags."
        ),
    )
    async def sdlc_status(request: Request) -> SdlcStatusResponse:
        return request.app.state.container.orchestrator.status()

    @router.post(
        "/sdlc/faults/toggle",
        summary="Toggle faults across platform layers or QA eval gate for Gate F testing",
        description=(
            "STATE-MUTATING FAULT INJECTION ENDPOINT: simulates or restores outages in phases "
            "08, 10, 11, 12, 13, or forces QA eval regression ('eval'). Reset afterward."
        ),
    )
    async def toggle_fault(payload: ToggleSdlcFaultRequest, request: Request) -> dict[str, Any]:
        return request.app.state.container.orchestrator.toggle_fault(
            target_phase=payload.target_phase,
            fault_active=payload.fault_active,
        )

    @router.post(
        "/sdlc/candidates/submit",
        response_model=CandidateRunRecord,
        summary="Submit synthetic candidate through build -> S3 artifact -> eval -> promote flow",
        description=(
            "Platform-side Gate F flow (mock/local validation): validates uniqueness, builds "
            "candidate, stores immutable SHA-256 manifest in S3/mock, runs the golden test set, "
            "and optionally promotes or rolls back."
        ),
    )
    async def submit_candidate(
        payload: CandidateSubmissionRequest, request: Request, response: Response
    ) -> CandidateRunRecord:
        pipeline = request.app.state.container.pipeline
        try:
            rec = pipeline.submit_and_run(payload)
        except DuplicateCandidateError as exc:
            raise HTTPException(
                status_code=409,
                detail={"error_code": "DUPLICATE_CANDIDATE", "message": str(exc)},
            ) from exc
        response.headers["X-Correlation-Id"] = rec.correlation_id
        return rec

    @router.post(
        "/sdlc/candidates/promote",
        response_model=PromotionRecord,
        summary="Promote an approved candidate with explicit approver decision",
        description=(
            "Requires candidate state == 'approved'. Simulating promotion failure triggers "
            "automatic rollback to the previous known-good version."
        ),
    )
    async def promote_candidate(
        payload: PromoteCandidateRequest, request: Request
    ) -> PromotionRecord:
        pipeline = request.app.state.container.pipeline
        try:
            return pipeline.promote_candidate(payload)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except InvalidStateTransitionError as exc:
            raise HTTPException(
                status_code=409,
                detail={"error_code": "INVALID_STATE_TRANSITION", "message": str(exc)},
            ) from exc

    @router.post(
        "/sdlc/candidates/rollback",
        response_model=PromotionRecord,
        summary="Restore active candidate version to previous known-good release",
        description=(
            "STATE-MUTATING RECOVERY ENDPOINT: reverts active_version to the previous known-good "
            "candidate in version_history."
        ),
    )
    async def rollback_candidate(payload: RollbackRequest, request: Request) -> PromotionRecord:
        pipeline = request.app.state.container.pipeline
        try:
            return pipeline.rollback_release(payload)
        except RollbackFailedError as exc:
            raise HTTPException(
                status_code=422,
                detail={"error_code": "ROLLBACK_FAILED", "message": str(exc)},
            ) from exc

    @router.get(
        "/sdlc/candidates/{candidate_id}",
        response_model=CandidateRunRecord,
        summary="Inspect candidate run state, manifest, evaluation result, and evidence links",
        description="Read-only lookup of a processed AI SDLC candidate run.",
    )
    async def get_candidate(candidate_id: str, request: Request) -> CandidateRunRecord:
        try:
            return request.app.state.container.pipeline.get_candidate(candidate_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
