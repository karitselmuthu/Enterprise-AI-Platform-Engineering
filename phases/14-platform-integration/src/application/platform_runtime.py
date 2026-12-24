"""Composes Phases 01-13 in-process to run unified Gate E workflows without logic duplication."""

import os
import tempfile
import time
import uuid
from collections.abc import Callable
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


class StepTimer:
    """Measures each platform step of one request so real latencies reach telemetry."""

    def __init__(self) -> None:
        self.start_ns = time.perf_counter_ns()
        self.steps: list[dict[str, Any]] = []

    def elapsed_ms(self) -> float:
        """Return milliseconds since the request started."""
        return round((time.perf_counter_ns() - self.start_ns) / 1_000_000.0, 3)

    def call(self, layer: str, operation: str, request: Callable[[], Any]) -> Any:
        """Run one step, record its duration and status, and return its response."""
        began_ns = time.perf_counter_ns()
        status = "ERROR"
        try:
            response = request()
            if response.status_code < 400:
                status = "OK"
            elif response.status_code in {401, 403}:
                status = "DENIED"
            return response
        finally:
            self.steps.append(
                {
                    "layer": layer,
                    "operation": operation,
                    "status": status,
                    "start_offset_ms": round((began_ns - self.start_ns) / 1_000_000.0, 3),
                    "latency_ms": round((time.perf_counter_ns() - began_ns) / 1_000_000.0, 3),
                    "model_id": None,
                }
            )

    def mark_last(self, *, status: str | None = None, model_id: str | None = None) -> None:
        """Correct the last step when its outcome is only known from the response body."""
        if status is not None:
            self.steps[-1]["status"] = status
        if model_id is not None:
            self.steps[-1]["model_id"] = model_id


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

        # Offline evaluation runs must not reach production dashboards or the audit file.
        layer_env = dict(os.environ)
        if self.settings.offline_evaluation:
            layer_env["OBS_EXPORT_MODE"] = "off"
            layer_env["SEC_AUDIT_LOG_PATH"] = ""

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
            "10": p10["create_security_app"](
                settings=p10["load_security_settings"](env_overrides=layer_env)
            ),
            "11": p11["create_observability_app"](
                settings=p11["load_observability_settings"](env_overrides=layer_env)
            ),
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
        timer = StepTimer()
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
        gw = timer.call(
            "01-api-gateway-ingress",
            "validate",
            lambda: self.clients["01"].post(
                "/api/v1/requests/validate",
                headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": corr_id},
                json={
                    "tenant_id": req.tenant_id,
                    "actor_id": req.actor_id,
                    "category": "knowledge-query",
                    "payload": {"query": req.document_query},
                },
            ),
        )
        executed.append("01")
        if gw.status_code != 200:
            timer.mark_last(status="DENIED")
            return self._finish(
                corr_id,
                timer,
                token,
                status="DENIED",
                reason_code="INGRESS_UNAUTHORIZED",
                layers=executed,
            )

        # 2. Phase 10 Security & Input Guardrail Check on every untrusted text field
        blocked, allowed_tools = self._screen_request(req, corr_id, timer)
        executed.append("10")
        if blocked is not None:
            status, reason_code = blocked
            return self._finish(
                corr_id,
                timer,
                token,
                status=status,
                reason_code=reason_code,
                layers=executed,
            )

        # 3. Phase 03 Workflow + Phase 02 Compute Runtime
        rt = timer.call(
            "02-compute-runtime",
            "tasks.execute",
            lambda: self.clients["02"].post(
                "/tasks/execute",
                json={
                    "task_id": f"task-{corr_id}",
                    "tenant_id": req.tenant_id,
                    "actor_id": req.actor_id,
                    "category": "knowledge-query",
                    "payload": {"goal": req.goal},
                },
            ),
        )
        assert rt.status_code == 200, rt.text
        wf = timer.call(
            "03-workflow-orchestration",
            "executions.start",
            lambda: self.clients["03"].post(
                "/executions",
                json={
                    "tenant_id": req.tenant_id,
                    "actor_id": req.actor_id,
                    "category": "knowledge-query",
                    "payload": {"goal": req.goal},
                    "idempotency_key": f"wf-{corr_id}",
                },
            ),
        ).json()
        executed.extend(["03", "02"])

        # 4. Phase 04 State, Phase 05 Idempotent Event & Phase 06 Cache Read-Through
        st = timer.call(
            "04-state-agent-memory",
            "state.put",
            lambda: self.clients["04"].put(
                f"/state/{req.tenant_id}/gate-e-last",
                headers={"X-Tenant-ID": req.tenant_id},
                json={
                    "data": {"correlation_id": corr_id, "goal": req.goal},
                    "expected_version": self._state_version,
                },
            ),
        )
        assert st.status_code == 200
        self._state_version = st.json()["version"]

        timer.call(
            "05-messaging-events",
            "messages.publish",
            lambda: self.clients["05"].post(
                "/messages/publish",
                json={
                    "tenant_id": req.tenant_id,
                    "event_type": "gate-e.executed",
                    "idempotency_key": f"msg-{corr_id}",
                    "payload": {"corr_id": corr_id},
                },
            ),
        )
        timer.call(
            "05-messaging-events",
            "messages.consume",
            lambda: self.clients["05"].post("/messages/consume", json={"max_messages": 1}),
        )
        cache_key = {"tenant_id": req.tenant_id, "namespace": "gate-e", "resource_key": corr_id}
        timer.call(
            "06-caching-performance",
            "cache.fill",
            lambda: self.clients["06"].post("/workload/read", json=cache_key),
        )
        second_read = timer.call(
            "06-caching-performance",
            "cache.read",
            lambda: self.clients["06"].post("/workload/read", json=cache_key),
        ).json()
        executed.extend(["04", "05", "06"])

        # 5. Phase 07 RAG -> Phase 08 Inference -> Phase 09 Agent Runtime
        rag = timer.call(
            "07-data-ingestion-rag",
            "rag.retrieve",
            lambda: self.clients["07"].post(
                "/rag/retrieve",
                json={
                    "tenant_id": req.tenant_id,
                    "query": req.document_query,
                    "top_k": 2,
                    "min_similarity": 0.1,
                },
            ),
        ).json()
        rag_blocked = self._screen_retrieved_context(rag, corr_id, timer)
        executed.append("07")
        if rag_blocked is not None:
            status, reason_code = rag_blocked
            return self._finish(
                corr_id,
                timer,
                token,
                status=status,
                reason_code=reason_code,
                workflow_status=wf["status"],
                state_version=self._state_version,
                cache_hit=second_read["cache_hit"],
                layers=executed,
            )
        inf = timer.call(
            "08-model-inference-routing",
            "inference.complete",
            lambda: self.clients["08"].post(
                "/inference/complete",
                json={
                    "tenant_id": req.tenant_id,
                    "task_class": "rag-qa",
                    "prompt": req.prompt_text,
                    "context_chunks": [rag["context_text"]] if rag["answered"] else [],
                    "citations": rag.get("citations", []),
                    "allow_fallback": True,
                },
            ),
        )
        executed.append("08")
        if inf.status_code >= 500:
            return self._finish(
                corr_id,
                timer,
                token,
                status="FAILED",
                reason_code=inf.json().get("error_code", "PROVIDER_UNAVAILABLE"),
                workflow_status=wf["status"],
                state_version=self._state_version,
                cache_hit=second_read["cache_hit"],
                layers=executed,
            )
        inf_body = inf.json()
        timer.mark_last(model_id=inf_body["routed_model"])

        ag = timer.call(
            "09-agent-runtime-tools",
            "agent.run",
            lambda: self.clients["09"].post(
                "/agent/runs",
                json={
                    "tenant_id": req.tenant_id,
                    "goal": req.goal,
                    "allowed_tools": allowed_tools,
                },
                headers={"X-Correlation-Id": corr_id},
            ),
        ).json()
        executed.append("09")
        if ag["error_code"] == "TOOL_NOT_PERMITTED":
            timer.mark_last(status="DENIED")
            return self._finish(
                corr_id,
                timer,
                token,
                status="DENIED",
                reason_code="TOOL_NOT_PERMITTED",
                workflow_status=wf["status"],
                state_version=self._state_version,
                cache_hit=second_read["cache_hit"],
                routed_model=inf_body["routed_model"],
                layers=executed,
            )

        # 6. Phase 10 Egress Output Sanitization. The raw answer must never leave this method.
        raw_answer = f"{inf_body['output_text']} | {ag['final_answer']} | notify oncall@acme.com"
        san = timer.call(
            "10-security-governance",
            "guardrails.output",
            lambda: self.clients["10"].post(
                "/guardrails/output", json={"text": raw_answer, "correlation_id": corr_id}
            ),
        )
        if san.status_code != 200:
            return self._finish(
                corr_id,
                timer,
                token,
                status="FAILED",
                reason_code="OUTPUT_GUARDRAIL_UNAVAILABLE",
                layers=executed,
            )
        if not san.json()["safe"]:
            timer.mark_last(status="DENIED")
            return self._finish(
                corr_id,
                timer,
                token,
                status="DENIED",
                reason_code="OUTPUT_GUARDRAIL_BLOCKED",
                layers=executed,
            )
        clean_answer = san.json()["sanitized_text"]

        # 7. Phase 11 Quality Evaluation using the measured request latency
        ev = timer.call(
            "11-observability-agentops",
            "evaluations.run",
            lambda: self.clients["11"].post(
                "/evaluations/run",
                json={
                    "correlation_id": corr_id,
                    "prompt_version": self.settings.prompt_version,
                    "answer_text": clean_answer,
                    "question_text": req.prompt_text,
                    "grounded": bool(rag["answered"]),
                    "latency_ms": timer.elapsed_ms(),
                    "status": "OK",
                },
            ),
        ).json()
        executed.append("11")

        # 8. Phase 12 DR Snapshot & Route Check
        timer.call(
            "12-reliability-disaster-recovery",
            "dr.snapshot",
            lambda: self.clients["12"].post(
                "/dr/snapshots",
                json={
                    "workload_id": self.settings.default_workload,
                    "state": {"version": self._state_version, "corr_id": corr_id},
                },
            ),
        )
        dr = self.clients["12"].get("/dr/status").json()
        executed.append("12")

        # 9. Phase 13 FinOps Attribution
        usage = inf_body["usage"]
        fin = timer.call(
            "13-finops",
            "finops.usage",
            lambda: self.clients["13"].post(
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
            ),
        )
        executed.append("13")
        cost_usd = fin.json()["total_cost_usd"] if fin.status_code == 200 else 0.0

        return self._finish(
            corr_id,
            timer,
            token,
            status="COMPLETED",
            reason_code="GATE_E_COMPLETED",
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

    def _screen_request(
        self, req: PlatformExecuteRequest, corr_id: str, timer: StepTimer
    ) -> tuple[tuple[str, str] | None, list[str]]:
        """Return (status, reason) when blocked, plus the tools this role may use."""
        sec = timer.call(
            "10-security-governance",
            "policies.evaluate",
            lambda: self.clients["10"].post(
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
            ),
        )
        if sec.status_code != 200:
            return ("FAILED", "POLICY_ENGINE_UNAVAILABLE"), []
        if not sec.json()["allowed"]:
            timer.mark_last(status="DENIED")
            return ("DENIED", sec.json()["reason_code"]), []

        # The policy call above covers prompt_text; the agent and RAG inputs are checked here.
        for field, text in (("goal", req.goal), ("document_query", req.document_query)):
            check = timer.call(
                "10-security-governance",
                f"guardrails.input.{field}",
                lambda text=text: self.clients["10"].post(
                    "/guardrails/input", json={"text": text, "correlation_id": corr_id}
                ),
            )
            if check.status_code != 200:
                return ("FAILED", "POLICY_ENGINE_UNAVAILABLE"), []
            if not check.json()["safe"]:
                timer.mark_last(status="DENIED")
                return ("DENIED", check.json()["reason_code"]), []
        return None, sec.json()["allowed_tools"]

    def _screen_retrieved_context(
        self, rag: dict[str, Any], corr_id: str, timer: StepTimer
    ) -> tuple[str, str] | None:
        """Screen retrieved RAG passages through Phase 10 before passing them to the model."""
        if not rag.get("answered"):
            return None
        chunks = [str(h["excerpt"]) for h in rag.get("hits", []) if h.get("excerpt")]
        if not chunks and rag.get("context_text"):
            chunks = [str(rag["context_text"])]
        for idx, chunk in enumerate(chunks):
            check = timer.call(
                "10-security-governance",
                f"guardrails.input.document_{idx}",
                lambda text=chunk: self.clients["10"].post(
                    "/guardrails/input", json={"text": text, "correlation_id": corr_id}
                ),
            )
            if check.status_code != 200:
                return ("FAILED", "POLICY_ENGINE_UNAVAILABLE")
            if not check.json()["safe"]:
                timer.mark_last(status="DENIED")
                return ("DENIED", check.json()["reason_code"])
        return None

    def _emit_traces(self, corr_id: str, timer: StepTimer, token: str, *, status: str) -> None:
        """Send one entry for the whole request and one for each measured step."""
        overall = {"COMPLETED": "OK", "DENIED": "DENIED"}.get(status, "ERROR")
        request_step = {
            "layer": "14-platform-integration",
            "operation": "platform.execute",
            "status": overall,
            "start_offset_ms": 0.0,
            "latency_ms": timer.elapsed_ms(),
            "model_id": next((s["model_id"] for s in timer.steps if s["model_id"]), None),
        }
        events = [
            {
                **step,
                "correlation_id": corr_id,
                "prompt_version": self.settings.prompt_version,
                "attributes": {
                    "authorization": f"Bearer {token}",
                    "step_index": index,
                    "parent_operation": "platform.execute" if index else None,
                },
            }
            for index, step in enumerate([request_step, *timer.steps])
        ]
        self.clients["11"].post("/telemetry/traces/batch", json={"events": events})

    def _finish(
        self,
        corr_id: str,
        timer: StepTimer,
        token: str,
        *,
        status: Any,
        reason_code: str,
        layers: list[str],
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
        elapsed = timer.elapsed_ms()
        self._emit_traces(corr_id, timer, token, status=status)
        return PlatformExecuteResponse(
            correlation_id=corr_id,
            status=status,
            reason_code=reason_code,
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
