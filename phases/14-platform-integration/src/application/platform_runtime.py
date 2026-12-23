"""Composes Phases 01-13 in-process to run unified Gate E workflows without logic duplication."""

import tempfile
import time
import uuid
from contextlib import ExitStack
from pathlib import Path
from typing import Any

from config.settings import PlatformIntegrationSettings
from fastapi.testclient import TestClient
from handlers.phase_loader import load_phase_symbols

from application.models import (
    PlatformExecuteRequest,
    PlatformExecuteResponse,
    PlatformStatusResponse,
)


class PlatformRuntime:
    """Lifecycle manager composing validated Phase 01-13 FastAPI applications."""

    def __init__(self, settings: PlatformIntegrationSettings) -> None:
        self.settings = settings
        self._stack = ExitStack()
        self._tmp_dir = Path(tempfile.mkdtemp(prefix="eaipe_gate_e_"))
        self.clients: dict[str, TestClient] = {}
        self._gw_settings: Any = None
        self._issue_jwt: Any = None
        self._state_version = 0
        self._msg_side_effects = 0
        self._started = False

    def start(self) -> None:
        """Load and boot all 13 layer FastAPI apps and seed baseline Gate E fixtures."""
        if self._started:
            return

        p01 = load_phase_symbols(
            "01-api-gateway-ingress",
            {
                "application.main": ["create_app"],
                "config.settings": ["load_settings"],
                "handlers.authentication": ["issue_jwt"],
            },
        )
        p02 = load_phase_symbols(
            "02-compute-runtime",
            {
                "application.main": ["create_runtime_app"],
                "config.settings": ["load_runtime_settings"],
            },
        )
        p03 = load_phase_symbols(
            "03-workflow-orchestration",
            {
                "application.main": ["create_workflow_app"],
                "config.settings": ["load_workflow_settings"],
            },
        )
        p04 = load_phase_symbols(
            "04-state-agent-memory",
            {
                "application.main": ["create_state_app"],
                "config.settings": ["load_state_settings"],
            },
        )
        p05 = load_phase_symbols(
            "05-messaging-events",
            {
                "application.main": ["create_messaging_app"],
                "config.settings": ["load_messaging_settings"],
            },
        )
        p06 = load_phase_symbols(
            "06-caching-performance",
            {
                "application.main": ["create_cache_app"],
                "config.settings": ["load_cache_settings"],
            },
        )
        p07 = load_phase_symbols(
            "07-data-ingestion-rag",
            {"application.main": ["create_rag_app"], "config.settings": ["load_rag_settings"]},
        )
        p08 = load_phase_symbols(
            "08-model-inference-routing",
            {
                "application.main": ["create_inference_app"],
                "config.settings": ["load_inference_settings"],
            },
        )
        p09 = load_phase_symbols(
            "09-agent-runtime-tools",
            {"application.main": ["create_agent_app"], "config.settings": ["load_agent_settings"]},
        )
        p10 = load_phase_symbols(
            "10-security-governance",
            {
                "application.main": ["create_security_app"],
                "config.settings": ["load_security_settings"],
            },
        )
        p11 = load_phase_symbols(
            "11-observability-agentops",
            {
                "application.main": ["create_observability_app"],
                "config.settings": ["load_observability_settings"],
            },
        )
        p12 = load_phase_symbols(
            "12-reliability-disaster-recovery",
            {
                "application.main": ["create_reliability_app"],
                "config.settings": ["load_reliability_settings"],
            },
        )
        p13 = load_phase_symbols(
            "13-finops",
            {
                "application.main": ["create_finops_app"],
                "config.settings": ["load_finops_settings"],
            },
        )

        self._gw_settings = p01["load_settings"]()
        self._issue_jwt = p01["issue_jwt"]
        state_cfg = p04["load_state_settings"](
            env_overrides={
                "STATE_DB_PATH": str(self._tmp_dir / "state-primary.db"),
                "STATE_STANDBY_DB_PATH": str(self._tmp_dir / "state-standby.db"),
            }
        )

        apps: dict[str, Any] = {
            "01": p01["create_app"](settings=self._gw_settings),
            "02": p02["create_runtime_app"](
                settings=p02["load_runtime_settings"](
                    env_overrides={"RUNTIME_TASK_TIMEOUT_SECONDS": "1.0"}
                )
            ),
            "03": p03["create_workflow_app"](
                settings=p03["load_workflow_settings"](
                    env_overrides={"WORKFLOW_RETRY_DELAY_SECONDS": "0.0"}
                )
            ),
            "04": p04["create_state_app"](settings=state_cfg),
            "06": p06["create_cache_app"](
                settings=p06["load_cache_settings"](env_overrides={"CACHE_ORIGIN_DELAY_MS": "1.0"})
            ),
            "07": p07["create_rag_app"](settings=p07["load_rag_settings"]()),
            "08": p08["create_inference_app"](settings=p08["load_inference_settings"]()),
            "09": p09["create_agent_app"](settings=p09["load_agent_settings"]()),
            "10": p10["create_security_app"](settings=p10["load_security_settings"]()),
            "11": p11["create_observability_app"](settings=p11["load_observability_settings"]()),
            "12": p12["create_reliability_app"](settings=p12["load_reliability_settings"]()),
            "13": p13["create_finops_app"](settings=p13["load_finops_settings"]()),
        }

        def _msg_callback(_envelope: Any) -> dict[str, Any]:
            self._msg_side_effects += 1
            return {"processed": self._msg_side_effects}

        apps["05"] = p05["create_messaging_app"](
            settings=p05["load_messaging_settings"](
                env_overrides={"MSG_IDEMPOTENCY_DB_PATH": str(self._tmp_dir / "msg-idempotency.db")}
            ),
            side_effect_callback=_msg_callback,
        )

        for key in sorted(apps.keys()):
            self.clients[key] = self._stack.enter_context(TestClient(apps[key]))

        # Seed RAG document in Phase 07 & baseline state in Phase 04 + 06 + DR snapshot in 12
        self.clients["07"].post(
            "/documents/ingest",
            json={
                "tenant_id": self.settings.default_tenant_id,
                "doc_id": "sla-tier-gold",
                "title": "Enterprise Gold SLA",
                "content_type": "text/markdown",
                "content": (
                    "# Gold SLA\n"
                    "Gold SLA endpoints guarantee 200ms P95 latency and 365 day immutable audit "
                    "logging. Ticket INC-1042 qualifies for lookup_ticket and SLA credit checks."
                ),
                "classification": "internal",
            },
        )
        self.clients["12"].post(
            "/dr/snapshots",
            json={"workload_id": self.settings.default_workload, "state": {"bootstrapped": True}},
        )
        self._started = True

    def stop(self) -> None:
        """Close all mounted layer clients and release temporary state."""
        self._stack.close()
        self.clients.clear()
        self._started = False

    def status(self) -> PlatformStatusResponse:
        """Aggregate live health, DR, telemetry, and FinOps summary across layers."""
        dr = self.clients["12"].get("/dr/status").json()
        obs = self.clients["11"].get("/metrics").json()
        fin = self.clients["13"].get("/finops/summary").json()
        sec_ready = self.clients["10"].get("/ready").json()["status"]
        overall = "degraded" if sec_ready != "ready" or not dr["primary_healthy"] else "ready"
        return PlatformStatusResponse(
            status=overall,
            mounted_phases=sorted(self.clients.keys()),
            dr_status=dr,
            telemetry_metrics=obs,
            finops_summary=fin,
        )

    def toggle_fault(self, *, target_phase: str, fault_active: bool) -> dict[str, Any]:
        """Toggle controlled fault state on a composed platform layer."""
        mode = "unavailable" if fault_active else "ok"
        if target_phase == "08":
            for model_id in ("reasoning-pro", "balanced-std", "fast-lite"):
                self.clients["08"].post(
                    "/providers/toggle", json={"model_id": model_id, "fault_mode": mode}
                )
            return {"phase": "08", "fault_active": fault_active}
        if target_phase == "10":
            return (
                self.clients["10"]
                .post("/admin/toggle-outage", json={"policy_outage": fault_active})
                .json()
            )
        if target_phase == "11":
            return (
                self.clients["11"]
                .post("/telemetry/exporter/toggle", json={"exporter_outage": fault_active})
                .json()
            )
        if target_phase == "12":
            if fault_active:
                self.clients["12"].post("/dr/probe", json={"region": "primary", "healthy": False})
                return (
                    self.clients["12"]
                    .post("/dr/probe", json={"region": "primary", "healthy": False})
                    .json()
                )
            return (
                self.clients["12"]
                .post(
                    "/dr/recover",
                    json={"snapshot_id": "snap-0001", "restore_primary_health": True},
                )
                .json()
            )
        if target_phase == "13":
            return (
                self.clients["13"]
                .post("/finops/admin/toggle-outage", json={"outage": fault_active})
                .json()
            )
        raise ValueError(f"Unsupported fault target phase: {target_phase}")

    def execute(self, req: PlatformExecuteRequest) -> PlatformExecuteResponse:
        """Execute a complete Gate E request across all 13 layers."""
        start_ns = time.perf_counter_ns()
        corr_id = req.correlation_id or f"corr-gate-e-{uuid.uuid4().hex[:8]}"
        executed: list[str] = []

        # 1. Phase 01 Ingress JWT Authentication
        token = (
            "invalid.jwt.token"
            if req.simulate_invalid_jwt
            else self._issue_jwt(
                self._gw_settings,
                subject=req.actor_id,
                tenant_id=req.tenant_id,
                role=req.role,
                scopes=["requests:submit", "requests:validate"],
            )
        )
        gw = self.clients["01"].post(
            "/api/v1/requests/validate",
            headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": corr_id},
            json={
                "tenant_id": req.tenant_id,
                "actor_id": req.actor_id,
                "category": "knowledge-query",
                "payload": {"query": req.document_query},
            },
        )
        executed.append("01")
        if gw.status_code != 200:
            self._emit_trace(corr_id, "01-api-gateway-ingress", "validate", "DENIED", 1.0, token)
            return self._finish(
                corr_id,
                start_ns,
                status="DENIED",
                reason_code="INGRESS_UNAUTHORIZED",
                layers=executed,
            )

        # 2. Phase 10 Security & Input Guardrail Check
        sec = self.clients["10"].post(
            "/policies/evaluate",
            json={
                "tenant_id": req.tenant_id,
                "actor_id": req.actor_id,
                "role": req.role,
                "action": "invoke_tool",
                "tool_name": req.tool_name,
                "data_classification": req.data_classification,
                "prompt_text": req.prompt_text,
                "correlation_id": corr_id,
            },
        )
        executed.append("10")
        if sec.status_code >= 500:
            return self._finish(
                corr_id,
                start_ns,
                status="FAILED",
                reason_code="POLICY_ENGINE_UNAVAILABLE",
                layers=executed,
            )
        sec_body = sec.json()
        if not sec_body["allowed"]:
            self._emit_trace(
                corr_id, "10-security-governance", "policies.evaluate", "DENIED", 1.0, token
            )
            return self._finish(
                corr_id,
                start_ns,
                status="DENIED",
                reason_code=sec_body["reason_code"],
                layers=executed,
            )

        # 3. Phase 03 Workflow + Phase 02 Compute Runtime
        rt = self.clients["02"].post(
            "/tasks/execute",
            json={
                "task_id": f"task-{corr_id}",
                "tenant_id": req.tenant_id,
                "actor_id": req.actor_id,
                "category": "knowledge-query",
                "payload": {"goal": req.goal},
            },
        )
        assert rt.status_code == 200, rt.text
        wf = (
            self.clients["03"]
            .post(
                "/executions",
                json={
                    "tenant_id": req.tenant_id,
                    "actor_id": req.actor_id,
                    "category": "knowledge-query",
                    "payload": {"goal": req.goal},
                    "idempotency_key": f"wf-{corr_id}",
                },
            )
            .json()
        )
        executed.extend(["03", "02"])

        # 4. Phase 04 State, Phase 05 Idempotent Event & Phase 06 Cache Read-Through
        st = self.clients["04"].put(
            f"/state/{req.tenant_id}/gate-e-last",
            headers={"X-Tenant-ID": req.tenant_id},
            json={
                "data": {"correlation_id": corr_id, "goal": req.goal},
                "expected_version": self._state_version,
            },
        )
        assert st.status_code == 200
        self._state_version = st.json()["version"]

        self.clients["05"].post(
            "/messages/publish",
            json={
                "tenant_id": req.tenant_id,
                "event_type": "gate-e.executed",
                "idempotency_key": f"msg-{corr_id}",
                "payload": {"corr_id": corr_id},
            },
        )
        self.clients["05"].post("/messages/consume", json={"max_messages": 1})
        cache_key = {"tenant_id": req.tenant_id, "namespace": "gate-e", "resource_key": corr_id}
        self.clients["06"].post("/workload/read", json=cache_key)
        second_read = self.clients["06"].post("/workload/read", json=cache_key).json()
        executed.extend(["04", "05", "06"])

        # 5. Phase 07 RAG -> Phase 08 Inference -> Phase 09 Agent Runtime
        rag = (
            self.clients["07"]
            .post(
                "/rag/retrieve",
                json={
                    "tenant_id": req.tenant_id,
                    "query": req.document_query,
                    "top_k": 2,
                    "min_similarity": 0.1,
                },
            )
            .json()
        )
        inf = self.clients["08"].post(
            "/inference/complete",
            json={
                "tenant_id": req.tenant_id,
                "task_class": "rag-qa",
                "prompt": req.prompt_text,
                "context_chunks": [rag["context_text"]] if rag["answered"] else [],
                "citations": rag.get("citations", []),
                "allow_fallback": True,
            },
        )
        executed.extend(["07", "08"])
        if inf.status_code >= 500:
            self._emit_trace(
                corr_id, "08-model-inference-routing", "inference.complete", "ERROR", 2.0, token
            )
            return self._finish(
                corr_id,
                start_ns,
                status="FAILED",
                reason_code=inf.json().get("error_code", "PROVIDER_UNAVAILABLE"),
                workflow_status=wf["status"],
                state_version=self._state_version,
                cache_hit=second_read["cache_hit"],
                layers=executed,
            )
        inf_body = inf.json()

        ag = (
            self.clients["09"]
            .post(
                "/agent/runs",
                json={"tenant_id": req.tenant_id, "goal": req.goal},
                headers={"X-Correlation-Id": corr_id},
            )
            .json()
        )
        executed.append("09")

        # 6. Phase 10 Egress Output Sanitization
        raw_answer = f"{inf_body['output_text']} | {ag['final_answer']} | notify oncall@acme.com"
        san = (
            self.clients["10"]
            .post("/guardrails/output", json={"text": raw_answer, "correlation_id": corr_id})
            .json()
        )
        clean_answer = san["sanitized_text"]

        # 7. Phase 11 Correlated Telemetry & Quality Evaluation
        self._emit_trace(
            corr_id,
            "14-platform-integration",
            "platform.execute",
            "OK",
            12.0,
            token,
            model_id=inf_body["routed_model"],
        )
        ev = (
            self.clients["11"]
            .post(
                "/evaluations/run",
                json={
                    "correlation_id": corr_id,
                    "prompt_version": self.settings.prompt_version,
                    "answer_text": clean_answer,
                    "grounded": bool(rag["answered"]),
                    "latency_ms": 25.0,
                    "status": "OK",
                },
            )
            .json()
        )
        executed.append("11")

        # 8. Phase 12 DR Snapshot & Route Check
        self.clients["12"].post(
            "/dr/snapshots",
            json={
                "workload_id": self.settings.default_workload,
                "state": {"version": self._state_version, "corr_id": corr_id},
            },
        )
        dr = self.clients["12"].get("/dr/status").json()
        executed.append("12")

        # 9. Phase 13 FinOps Attribution
        usage = inf_body["usage"]
        fin = self.clients["13"].post(
            "/finops/usage",
            json={
                "correlation_id": corr_id,
                "tenant_id": req.tenant_id,
                "workload": self.settings.default_workload,
                "environment": self.settings.environment,
                "model_id": inf_body["routed_model"],
                "input_tokens": usage["prompt_tokens"],
                "output_tokens": usage["completion_tokens"],
                "compute_seconds": 0.5 * max(1, ag["tool_calls_executed"]),
            },
        )
        executed.append("13")
        cost_usd = fin.json()["total_cost_usd"] if fin.status_code == 200 else 0.0

        return self._finish(
            corr_id,
            start_ns,
            status="COMPLETED",
            reason_code="GATE_E_COMPLETED",
            final_answer=raw_answer,
            sanitized_output=clean_answer,
            workflow_status=wf["status"],
            state_version=self._state_version,
            cache_hit=second_read["cache_hit"],
            routed_model=inf_body["routed_model"],
            eval_score=ev["eval_score"],
            eval_passed=ev["passed"],
            dr_region=dr["active_region"],
            total_cost_usd=cost_usd,
            layers=executed,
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
        self.clients["11"].post(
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
        layers: list[str],
        final_answer: str = "",
        sanitized_output: str = "",
        workflow_status: str | None = None,
        state_version: int = 0,
        cache_hit: bool = False,
        routed_model: str | None = None,
        eval_score: float = 0.0,
        eval_passed: bool = False,
        dr_region: str = "us-east-1",
        total_cost_usd: float = 0.0,
    ) -> PlatformExecuteResponse:
        elapsed = round((time.perf_counter_ns() - start_ns) / 1_000_000.0, 3)
        return PlatformExecuteResponse(
            correlation_id=corr_id,
            status=status,
            reason_code=reason_code,
            final_answer=final_answer,
            sanitized_output=sanitized_output,
            workflow_status=workflow_status,
            state_version=state_version,
            cache_hit=cache_hit,
            routed_model=routed_model,
            eval_score=eval_score,
            eval_passed=eval_passed,
            dr_region=dr_region,
            total_cost_usd=total_cost_usd,
            layers_executed=layers,
            latency_ms=elapsed,
        )
