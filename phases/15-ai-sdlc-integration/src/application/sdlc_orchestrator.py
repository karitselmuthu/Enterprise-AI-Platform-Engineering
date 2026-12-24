"""Closed-loop AI SDLC orchestrator connecting Triage..SRE across Phases 01-14."""

import time
import uuid
from typing import Any

from config.settings import AiSdlcSettings
from handlers.localstack_clients import LocalPlatformAdapter
from handlers.platform_bridge import PlatformBridge

from application.models import (
    SdlcExecuteRequest,
    SdlcExecuteResponse,
    SdlcIncidentReviewRequest,
    SdlcIncidentReviewResponse,
    SdlcStatusResponse,
    SdlcTriageRequest,
    SdlcTriageResponse,
)
from application.triage_service import RegisterTamperedError, TriageService


def _elapsed_ms(start_ns: int) -> float:
    """Return measured milliseconds since start_ns."""
    return round((time.perf_counter_ns() - start_ns) / 1_000_000.0, 3)


class SdlcOrchestrator:
    """Executes Work Intake, Architect, Coder, QA Gate, Release, and SRE feedback."""

    def __init__(
        self,
        settings: AiSdlcSettings,
        bridge: PlatformBridge,
        adapter: LocalPlatformAdapter | None = None,
    ) -> None:
        self.settings = settings
        self.bridge = bridge
        self.adapter = adapter
        self.triage = TriageService()
        self._state_version = 0
        self._eval_regression_forced = False

    def start(self) -> None:
        self.bridge.start()

    def stop(self) -> None:
        self.bridge.stop()

    def status(self) -> SdlcStatusResponse:
        clients = self.bridge.clients
        dr = clients["12"].get("/dr/status").json()
        obs = clients["11"].get("/metrics").json()
        fin = clients["13"].get("/finops/summary").json()
        sec_ready = clients["10"].get("/ready").json()["status"]
        overall = (
            "degraded"
            if sec_ready != "ready" or not dr["primary_healthy"] or self._eval_regression_forced
            else "ready"
        )
        return SdlcStatusResponse(
            status=overall,
            mounted_phases=sorted(clients.keys()),
            eval_regression_forced=self._eval_regression_forced,
            dr_status=dr,
            telemetry_metrics=obs,
            finops_summary=fin,
        )

    def toggle_fault(self, *, target_phase: str, fault_active: bool) -> dict[str, Any]:
        if target_phase == "eval":
            self._eval_regression_forced = fault_active
            return {"target": "eval", "fault_active": fault_active}
        if target_phase in ("s3", "codebuild", "iam") and self.adapter is not None:
            if target_phase == "s3":
                self.adapter.fault_storage_unavailable = fault_active
            elif target_phase == "codebuild":
                self.adapter.fault_build_timeout = fault_active
            else:
                self.adapter.fault_access_denied = fault_active
            return {"target": target_phase, "fault_active": fault_active}
        return self.bridge.toggle_fault(target_phase=target_phase, fault_active=fault_active)

    def _screen_and_auth(
        self,
        *,
        corr_id: str,
        tenant_id: str,
        actor_id: str,
        role: str,
        untrusted_text: str,
        simulate_invalid_jwt: bool = False,
    ) -> tuple[bool, str, str]:
        start_ns = time.perf_counter_ns()
        clients = self.bridge.clients
        token = (
            "invalid.jwt.token"
            if simulate_invalid_jwt
            else self.bridge.issue_jwt(tenant_id=tenant_id, actor_id=actor_id, role=role)
        )
        gw = clients["01"].post(
            "/api/v1/requests/validate",
            headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": corr_id},
            json={
                "tenant_id": tenant_id,
                "actor_id": actor_id,
                "category": "knowledge-query",
                "payload": {"query": "AI SDLC gate check"},
            },
        )
        if gw.status_code != 200:
            self._emit_trace(
                corr_id,
                "01-api-gateway-ingress",
                "triage.auth",
                "DENIED",
                _elapsed_ms(start_ns),
                token,
            )
            return False, "INGRESS_UNAUTHORIZED", token

        sec = clients["10"].post(
            "/policies/evaluate",
            json={
                "tenant_id": tenant_id,
                "actor_id": actor_id,
                "role": role,
                "action": "invoke_tool",
                "tool_name": "lookup_ticket",
                "data_classification": "internal",
                "prompt_text": untrusted_text,
                "correlation_id": corr_id,
            },
        )
        if sec.status_code >= 500:
            return False, "POLICY_ENGINE_UNAVAILABLE", token
        sec_body = sec.json()
        if not sec_body["allowed"]:
            self._emit_trace(
                corr_id,
                "10-security-governance",
                "triage.guard",
                "DENIED",
                _elapsed_ms(start_ns),
                token,
            )
            return False, sec_body["reason_code"], token
        return True, "OK", token

    def run_triage(self, req: SdlcTriageRequest) -> SdlcTriageResponse:
        start_ns = time.perf_counter_ns()
        corr_id = req.correlation_id or f"corr-gate-f-{uuid.uuid4().hex[:8]}"
        issue_dicts = [i.model_dump() for i in req.issues]
        untrusted = " | ".join(f"{i['id']}:{i['title']}:{i['description']}" for i in issue_dicts)

        ok, code, token = self._screen_and_auth(
            corr_id=corr_id,
            tenant_id=req.tenant_id,
            actor_id=req.actor_id,
            role=req.role,
            untrusted_text=untrusted[:4000] or "empty backlog",
        )
        if not ok:
            status = "FAILED" if code == "POLICY_ENGINE_UNAVAILABLE" else "DENIED"
            return SdlcTriageResponse(correlation_id=corr_id, status=status, reason_code=code)

        try:
            res = self.triage.run_triage(
                issues=issue_dicts,
                proposed_rows=req.proposed_rows,
                sre_followups=req.sre_followups,
                expected_register_sha256=req.expected_register_sha256,
            )
        except RegisterTamperedError:
            self._emit_trace(
                corr_id,
                "15-ai-sdlc-integration",
                "triage.hash",
                "DENIED",
                _elapsed_ms(start_ns),
                token,
            )
            return SdlcTriageResponse(
                correlation_id=corr_id,
                status="FAILED",
                reason_code="REGISTER_TAMPERED",
            )

        clients = self.bridge.clients
        st = clients["04"].put(
            f"/state/{req.tenant_id}/sdlc-triage-{corr_id}",
            headers={"X-Tenant-ID": req.tenant_id},
            json={
                "data": {
                    "register_sha256": res.register_sha256,
                    "approved_scope": res.approved_scope,
                },
                "expected_version": 0,
            },
        )
        assert st.status_code == 200
        clients["06"].post(
            "/workload/read",
            json={"tenant_id": req.tenant_id, "namespace": "sdlc", "resource_key": corr_id},
        )
        self._emit_trace(
            corr_id,
            "15-ai-sdlc-integration",
            "triage.prioritize",
            "OK",
            _elapsed_ms(start_ns),
            token,
        )
        return SdlcTriageResponse(
            correlation_id=corr_id,
            status="COMPLETED",
            reason_code="TRIAGE_COMPLETED",
            register_sha256=res.register_sha256,
            readiness_scores=res.readiness_scores,
            readiness_status=res.readiness_status,
            ordered_rows=res.ordered_rows,
            corrections_by_code=res.corrections,
            repair_needed=res.repair_needed,
            approved_scope=res.approved_scope,
            triage_plan_md=res.triage_plan_md,
        )

    def execute_pipeline(self, req: SdlcExecuteRequest) -> SdlcExecuteResponse:
        start_ns = time.perf_counter_ns()
        corr_id = req.correlation_id or f"corr-gate-f-{uuid.uuid4().hex[:8]}"
        stages: list[str] = []
        issue_dicts = [i.model_dump() for i in req.issues]
        untrusted = " | ".join(f"{i['id']}:{i['title']}:{i['description']}" for i in issue_dicts)

        ok, code, token = self._screen_and_auth(
            corr_id=corr_id,
            tenant_id=req.tenant_id,
            actor_id=req.actor_id,
            role=req.role,
            untrusted_text=untrusted[:4000],
            simulate_invalid_jwt=req.simulate_invalid_jwt,
        )
        stages.append("triage")
        if not ok:
            status = "FAILED" if code == "POLICY_ENGINE_UNAVAILABLE" else "DENIED"
            return self._finish(corr_id, start_ns, status=status, reason_code=code, stages=stages)

        tr = self.triage.run_triage(
            issues=issue_dicts,
            proposed_rows=req.proposed_rows,
            sre_followups=req.sre_followups,
        )
        if not tr.approved_scope:
            return self._finish(
                corr_id,
                start_ns,
                status="BLOCKED",
                reason_code="NO_APPROVED_SCOPE",
                stages=stages,
                corrections=tr.corrections,
                repair_needed=tr.repair_needed,
            )

        clients = self.bridge.clients
        st = clients["04"].put(
            f"/state/{req.tenant_id}/gate-f-scope",
            headers={"X-Tenant-ID": req.tenant_id},
            json={
                "data": {"register_sha256": tr.register_sha256, "scope": tr.approved_scope},
                "expected_version": self._state_version,
            },
        )
        assert st.status_code == 200
        self._state_version = st.json()["version"]

        # 2. Architect Stage (Phase 07 RAG + Phase 08 Design Brief)
        stages.append("architect")
        rag = (
            clients["07"]
            .post(
                "/rag/retrieve",
                json={
                    "tenant_id": req.tenant_id,
                    "query": "AI SDLC Gate F triage readiness ordering evaluation standards",
                    "top_k": 2,
                    "min_similarity": 0.1,
                },
            )
            .json()
        )
        inf_start_ns = time.perf_counter_ns()
        arch_inf = clients["08"].post(
            "/inference/complete",
            json={
                "tenant_id": req.tenant_id,
                "task_class": "rag-qa",
                "prompt": f"Architect plan for {','.join(tr.approved_scope)}",
                "context_chunks": [rag["context_text"]] if rag["answered"] else [],
                "citations": rag.get("citations", []),
                "allow_fallback": True,
            },
        )
        if arch_inf.status_code >= 500:
            self._emit_trace(
                corr_id,
                "08-model-inference-routing",
                "architect.inf",
                "ERROR",
                _elapsed_ms(inf_start_ns),
                token,
            )
            return self._finish(
                corr_id,
                start_ns,
                status="FAILED",
                reason_code=arch_inf.json().get("error_code", "PROVIDER_UNAVAILABLE"),
                stages=stages,
                approved_scope=tr.approved_scope,
                corrections=tr.corrections,
                repair_needed=tr.repair_needed,
            )
        arch_body = arch_inf.json()

        # 3. Coder Stage (Phase 08 Code Patch + Phase 09 Bounded Agent Run)
        stages.append("coder")
        ag = (
            clients["09"]
            .post(
                "/agent/runs",
                json={
                    "tenant_id": req.tenant_id,
                    "goal": f"Implement {','.join(tr.approved_scope)} using {req.release_target}",
                },
                headers={"X-Correlation-Id": corr_id},
            )
            .json()
        )

        # 4. QA Stage (Phase 10 Output Sanitize + Phase 11 Telemetry/Eval + Phase 13 FinOps Budget)
        stages.append("qa")
        raw_summary = (
            f"Release {req.release_target} scope={','.join(tr.approved_scope)} | "
            f"{arch_body['output_text']} | {ag['final_answer']} | notify release-bot@acme.com"
        )
        san = (
            clients["10"]
            .post("/guardrails/output", json={"text": raw_summary, "correlation_id": corr_id})
            .json()
        )
        clean_summary = san["sanitized_text"]

        ev = (
            clients["11"]
            .post(
                "/evaluations/run",
                json={
                    "correlation_id": corr_id,
                    "prompt_version": self.settings.prompt_version,
                    "answer_text": clean_summary,
                    "grounded": bool(rag["answered"]),
                    "latency_ms": _elapsed_ms(start_ns),
                    "status": "OK",
                },
            )
            .json()
        )
        eff_score = float(ev["eval_score"])
        if req.simulated_eval_score is not None:
            eff_score = min(eff_score, req.simulated_eval_score)
        if self._eval_regression_forced:
            eff_score = 0.42
        eval_passed = eff_score >= self.settings.min_eval_score and bool(ev["passed"])

        usage = arch_body["usage"]
        fin = clients["13"].post(
            "/finops/usage",
            json={
                "correlation_id": corr_id,
                "tenant_id": req.tenant_id,
                "workload": self.settings.default_workload,
                "environment": self.settings.environment,
                "model_id": arch_body["routed_model"],
                "input_tokens": usage["prompt_tokens"],
                "output_tokens": usage["completion_tokens"],
                "compute_seconds": 0.5 * max(1, ag["tool_calls_executed"]),
            },
        )
        budget_res = clients["13"].get(f"/finops/budgets/{req.tenant_id}")
        budget_status = (
            budget_res.json().get("status", "OK") if budget_res.status_code == 200 else "OK"
        )
        budget_blocked = fin.status_code == 402 or budget_status == "EXCEEDED"
        cost_usd = fin.json()["total_cost_usd"] if fin.status_code == 200 else 0.0

        self._emit_trace(
            corr_id,
            "15-ai-sdlc-integration",
            "sdlc.qa",
            "OK" if eval_passed and not budget_blocked else "ERROR",
            _elapsed_ms(start_ns),
            token,
            model_id=arch_body["routed_model"],
        )

        if not eval_passed:
            return self._finish(
                corr_id,
                start_ns,
                status="BLOCKED",
                reason_code="QA_EVAL_REGRESSION_BLOCKED",
                stages=stages,
                approved_scope=tr.approved_scope,
                corrections=tr.corrections,
                repair_needed=tr.repair_needed,
                routed_model=arch_body["routed_model"],
                eval_score=eff_score,
                eval_passed=False,
                release_status="BLOCKED",
                total_cost_usd=cost_usd,
                sanitized_summary=clean_summary,
            )

        if budget_blocked:
            return self._finish(
                corr_id,
                start_ns,
                status="BLOCKED",
                reason_code="FINOPS_BUDGET_BLOCKED",
                stages=stages,
                approved_scope=tr.approved_scope,
                corrections=tr.corrections,
                repair_needed=tr.repair_needed,
                routed_model=arch_body["routed_model"],
                eval_score=eff_score,
                eval_passed=True,
                release_status="BLOCKED",
                total_cost_usd=cost_usd,
                sanitized_summary=clean_summary,
            )

        # 5. Release Stage (Approval pause vs. Phase 03/05 promotion + Phase 12 DR snapshot)
        stages.append("release")
        if self.settings.require_release_approval and not req.approve_release:
            return self._finish(
                corr_id,
                start_ns,
                status="AWAITING_APPROVAL",
                reason_code="RELEASE_APPROVAL_REQUIRED",
                stages=stages,
                approved_scope=tr.approved_scope,
                corrections=tr.corrections,
                repair_needed=tr.repair_needed,
                routed_model=arch_body["routed_model"],
                eval_score=eff_score,
                eval_passed=True,
                release_status="PENDING_APPROVAL",
                total_cost_usd=cost_usd,
                sanitized_summary=clean_summary,
            )

        clients["03"].post(
            "/executions",
            json={
                "tenant_id": req.tenant_id,
                "actor_id": req.actor_id,
                "category": "deployment-approval",
                "payload": {"release_target": req.release_target, "scope": tr.approved_scope},
                "idempotency_key": f"rel-wf-{corr_id}",
            },
        )
        pub_rel = clients["05"].post(
            "/messages/publish",
            json={
                "tenant_id": req.tenant_id,
                "event_type": "workflow.task.dispatched",
                "idempotency_key": f"rel-evt-{corr_id}"[:64],
                "payload": {"release_target": req.release_target, "scope": tr.approved_scope},
            },
        )
        assert pub_rel.status_code in (200, 202), pub_rel.text
        clients["05"].post("/messages/consume", json={"max_messages": 1})
        clients["12"].post(
            "/dr/snapshots",
            json={
                "workload_id": self.settings.default_workload,
                "state": {"release": req.release_target, "version": self._state_version},
            },
        )
        dr = clients["12"].get("/dr/status").json()

        # 6. SRE Ready Observation Stage
        stages.append("sre")
        return self._finish(
            corr_id,
            start_ns,
            status="COMPLETED",
            reason_code="GATE_F_COMPLETED",
            stages=stages,
            approved_scope=tr.approved_scope,
            corrections=tr.corrections,
            repair_needed=tr.repair_needed,
            routed_model=arch_body["routed_model"],
            eval_score=eff_score,
            eval_passed=True,
            release_status="PROMOTED",
            dr_region=dr["active_region"],
            total_cost_usd=cost_usd,
            sanitized_summary=clean_summary,
        )

    def record_sre_incident_review(
        self, req: SdlcIncidentReviewRequest
    ) -> SdlcIncidentReviewResponse:
        """Emit SRE follow-up event and verify Triage gates it as Needs detail first."""
        start_ns = time.perf_counter_ns()
        corr_id = req.correlation_id or f"corr-gate-f-sre-{uuid.uuid4().hex[:8]}"
        clients = self.bridge.clients
        pub_sre = clients["05"].post(
            "/messages/publish",
            json={
                "tenant_id": req.tenant_id,
                "event_type": "notification.dispatch",
                "idempotency_key": f"sre-{req.incident_id}-{corr_id}"[:64],
                "payload": {"incident_id": req.incident_id, "summary": req.summary},
            },
        )
        assert pub_sre.status_code in (200, 202), pub_sre.text
        consumed = clients["05"].post("/messages/consume", json={"max_messages": 1}).json()
        event_status = (
            "PROCESSED"
            if any(o.get("outcome") == "PROCESSED" for o in consumed.get("outcomes", []))
            else "QUEUED"
        )

        followup_id = f"SRE-{req.incident_id}"
        # Pass draft trying to mark SRE follow-up "Start now" to prove ordering.py demotes it
        draft_rows = [
            ["1", followup_id, "Start now", req.summary, "none", "-"],
        ]
        res = self.triage.run_triage(
            issues=[],
            proposed_rows=draft_rows,
            sre_followups=[
                {
                    "id": followup_id,
                    "title": req.follow_up_title,
                    "description": req.summary,
                    "scope": req.impacted_phase,
                }
            ],
        )
        token = self.bridge.issue_jwt(
            tenant_id=req.tenant_id,
            actor_id=self.settings.default_actor_id,
            role=self.settings.default_role,
        )
        self._emit_trace(
            corr_id,
            "15-ai-sdlc-integration",
            "sre.incident_review",
            "OK",
            _elapsed_ms(start_ns),
            token,
        )

        return SdlcIncidentReviewResponse(
            correlation_id=corr_id,
            incident_id=req.incident_id,
            followup_issue_id=followup_id,
            readiness_status=res.readiness_status[followup_id],
            triage_decision=res.ordered_rows[0][2],
            in_approved_scope=followup_id in res.approved_scope,
            event_status=event_status,
            corrections_by_code=res.corrections,
        )

    def _emit_trace(
        self,
        corr_id: str,
        layer: str,
        operation: str,
        status: str,
        latency_ms: float,
        token: str,
        *,
        model_id: str | None = None,
    ) -> None:
        self.bridge.clients["11"].post(
            "/telemetry/traces",
            json={
                "correlation_id": corr_id,
                "layer": layer,
                "operation": operation,
                "status": status,
                "latency_ms": latency_ms,
                "prompt_version": self.settings.prompt_version,
                "model_id": model_id,
                "attributes": {"authorization": f"Bearer {token}"},
            },
        )

    @staticmethod
    def _finish(
        corr_id: str,
        start_ns: int,
        *,
        status: Any,
        reason_code: str,
        stages: list[str],
        approved_scope: list[str] | None = None,
        corrections: list[str] | None = None,
        repair_needed: bool = False,
        routed_model: str | None = None,
        eval_score: float = 0.0,
        eval_passed: bool = False,
        release_status: str = "NONE",
        dr_region: str = "us-east-1",
        total_cost_usd: float = 0.0,
        sanitized_summary: str = "",
    ) -> SdlcExecuteResponse:
        elapsed = round((time.perf_counter_ns() - start_ns) / 1_000_000.0, 3)
        return SdlcExecuteResponse(
            correlation_id=corr_id,
            status=status,
            reason_code=reason_code,
            stages_executed=stages,
            approved_scope=approved_scope or [],
            corrections_by_code=corrections or [],
            repair_needed=repair_needed,
            routed_model=routed_model,
            eval_score=eval_score,
            eval_passed=eval_passed,
            release_status=release_status,
            dr_region=dr_region,
            total_cost_usd=total_cost_usd,
            sanitized_summary=sanitized_summary,
            latency_ms=elapsed,
        )
