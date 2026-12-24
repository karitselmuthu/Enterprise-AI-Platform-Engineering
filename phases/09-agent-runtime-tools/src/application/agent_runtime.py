"""Bounded iterative agent loop with tool validation, approval pause, and resume."""

import json
import time
from threading import Lock
from typing import Any
from uuid import uuid4

from config.settings import AgentRuntimeSettings
from handlers.planner import (
    DefaultSyntheticPlanner,
    PlannerCallback,
    PlannerError,
    PlannerStepInput,
)
from handlers.session_store import AgentRunState, AgentSessionStore
from platform_shared.logging import get_logger
from tools.synthetic_tools import ToolExecutionContext

from application.models import (
    AgentRunResponse,
    AgentStepTrace,
    ApprovalDecisionRequest,
    PendingAction,
    StartAgentRunRequest,
)
from application.tool_registry import ToolExecutionError, ToolRegistry


class AgentRuntimeServiceError(Exception):
    """Domain error mapped cleanly to HTTP error envelopes."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


class AgentRuntime:
    """Executes bounded agent reasoning loops decoupled from Step Functions DAGs."""

    def __init__(
        self,
        settings: AgentRuntimeSettings,
        registry: ToolRegistry,
        store: AgentSessionStore,
        planner: DefaultSyntheticPlanner,
        planner_fn: PlannerCallback | None = None,
    ) -> None:
        self._settings = settings
        self._registry = registry
        self._store = store
        self._planner = planner
        self._planner_fn = planner_fn
        self._logger = get_logger("09-agent-runtime-tools")
        self._lock = Lock()
        self._total_tool_calls = 0

    def start_run(self, req: StartAgentRunRequest) -> AgentRunResponse:
        start = time.perf_counter()
        state = AgentRunState(
            run_id=f"agt-{uuid4().hex[:12]}",
            tenant_id=req.tenant_id,
            goal=req.goal,
            status="COMPLETED",
            max_steps=req.max_steps or self._settings.default_max_steps,
            max_tool_calls=(
                req.max_tool_calls
                if req.max_tool_calls is not None
                else self._settings.default_max_tool_calls
            ),
            planned_steps=req.planned_steps,
            simulate_tool_timeout=req.simulate_tool_timeout,
            simulate_malformed_tool_output=req.simulate_malformed_tool_output,
            interrupt_after_step=req.interrupt_after_step,
            allowed_tools=frozenset(req.allowed_tools) if req.allowed_tools is not None else None,
        )
        self._run_loop(state)
        self._store.save(state)
        elapsed = round((time.perf_counter() - start) * 1000.0, 3)
        self._log_run(state, elapsed)
        return state.to_response(elapsed)

    def get_run(self, run_id: str) -> AgentRunResponse:
        state = self._store.get(run_id)
        if state is None:
            raise AgentRuntimeServiceError(404, "RUN_NOT_FOUND", f"Agent run '{run_id}' not found")
        return state.to_response(0.0)

    def approve_run(self, run_id: str, req: ApprovalDecisionRequest) -> AgentRunResponse:
        start = time.perf_counter()
        state = self._store.get(run_id)
        if state is None:
            raise AgentRuntimeServiceError(404, "RUN_NOT_FOUND", f"Agent run '{run_id}' not found")
        if state.status != "AWAITING_APPROVAL" or state.pending_action is None:
            raise AgentRuntimeServiceError(
                409,
                "NOT_AWAITING_APPROVAL",
                f"Run '{run_id}' is in status '{state.status}', not AWAITING_APPROVAL",
            )

        pending = state.pending_action
        if not req.approved:
            state.trace.append(
                AgentStepTrace(
                    step_index=pending.step_index,
                    action_type="CALL_TOOL",
                    tool_name=pending.tool_name,
                    args=pending.args,
                    observation={"rejected_by": req.reviewer_id, "reason": req.reason or "denied"},
                    status="REJECTED",
                )
            )
            state.pending_action = None
            state.status = "REJECTED"
            state.final_answer = f"Action '{pending.tool_name}' rejected by {req.reviewer_id}."
            self._store.save(state)
            elapsed = round((time.perf_counter() - start) * 1000.0, 3)
            return state.to_response(elapsed)

        if state.tool_calls_executed >= state.max_tool_calls:
            state.pending_action = None
            state.status = "STOPPED_LOOP_LIMIT"
            state.error_code = "MAX_TOOL_CALLS_EXCEEDED"
            self._store.save(state)
            return state.to_response(round((time.perf_counter() - start) * 1000.0, 3))

        spec, parsed = self._registry.get_and_validate(pending.tool_name, pending.args)
        obs = self._execute_with_retry(state, spec, parsed)
        if obs is None:
            self._store.save(state)
            return state.to_response(round((time.perf_counter() - start) * 1000.0, 3))

        state.steps_executed += 1
        state.tool_calls_executed += 1
        with self._lock:
            self._total_tool_calls += 1
        state.trace.append(
            AgentStepTrace(
                step_index=pending.step_index,
                action_type="CALL_TOOL",
                tool_name=pending.tool_name,
                args=pending.args,
                observation={**obs, "approved_by": req.reviewer_id},
                status="SUCCEEDED",
            )
        )
        state.pending_action = None
        self._run_loop(state)
        self._store.save(state)
        elapsed = round((time.perf_counter() - start) * 1000.0, 3)
        self._log_run(state, elapsed)
        return state.to_response(elapsed)

    def interrupt_run(self, run_id: str) -> AgentRunResponse:
        state = self._store.get(run_id)
        if state is None:
            raise AgentRuntimeServiceError(404, "RUN_NOT_FOUND", f"Agent run '{run_id}' not found")
        if state.status in {"COMPLETED", "REJECTED", "FAILED", "STOPPED_LOOP_LIMIT"}:
            raise AgentRuntimeServiceError(
                409, "RUN_TERMINAL", f"Cannot interrupt terminal run in status '{state.status}'"
            )
        state.status = "INTERRUPTED"
        self._store.save(state)
        return state.to_response(0.0)

    def resume_run(
        self,
        run_id: str,
        clear_faults: bool = True,
    ) -> AgentRunResponse:
        start = time.perf_counter()
        state = self._store.get(run_id)
        if state is None:
            raise AgentRuntimeServiceError(404, "RUN_NOT_FOUND", f"Agent run '{run_id}' not found")
        if state.status != "INTERRUPTED":
            raise AgentRuntimeServiceError(
                409,
                "NOT_INTERRUPTED",
                f"Run '{run_id}' is in status '{state.status}', not INTERRUPTED",
            )
        state.interrupt_after_step = None
        if clear_faults:
            state.simulate_tool_timeout = False
            state.simulate_malformed_tool_output = False
        self._run_loop(state)
        self._store.save(state)
        elapsed = round((time.perf_counter() - start) * 1000.0, 3)
        self._log_run(state, elapsed)
        return state.to_response(elapsed)

    def _run_loop(self, state: AgentRunState) -> None:
        while True:
            if state.steps_executed >= state.max_steps:
                state.status = "STOPPED_LOOP_LIMIT"
                state.error_code = "MAX_STEPS_EXCEEDED"
                return

            plan_ctx = PlannerStepInput(
                tenant_id=state.tenant_id,
                goal=state.goal,
                step_index=state.steps_executed,
                trace=tuple(state.trace),
            )
            try:
                if self._planner_fn is not None and state.planned_steps is None:
                    action = self._planner_fn(plan_ctx)
                else:
                    action = self._planner.plan_next(plan_ctx, scripted_steps=state.planned_steps)
            except PlannerError as exc:
                state.status = "FAILED"
                state.error_code = exc.error_code
                self._store.save(state)
                raise AgentRuntimeServiceError(
                    exc.status_code, exc.error_code, exc.message
                ) from exc

            if action.action_type == "FINAL_ANSWER":
                state.trace.append(
                    AgentStepTrace(
                        step_index=state.steps_executed,
                        action_type="FINAL_ANSWER",
                        observation={"answer": action.answer_text or ""},
                        status="SUCCEEDED",
                    )
                )
                state.steps_executed += 1
                state.status = "COMPLETED"
                state.final_answer = action.answer_text or ""
                return

            tool_name = action.tool_name or ""
            try:
                # Checked here, before approval or execution, because the planner picks the
                # tool only now and it may differ from the one the caller declared.
                if state.allowed_tools is not None and tool_name not in state.allowed_tools:
                    raise ToolExecutionError(
                        "TOOL_NOT_PERMITTED", f"Role may not use tool '{tool_name}'"
                    )
                spec, parsed = self._registry.get_and_validate(tool_name, action.args)
            except ToolExecutionError as exc:
                state.trace.append(
                    AgentStepTrace(
                        step_index=state.steps_executed,
                        action_type="CALL_TOOL",
                        tool_name=tool_name,
                        args=action.args,
                        observation={"error": exc.message},
                        status="FAILED",
                    )
                )
                state.steps_executed += 1
                state.status = "FAILED"
                state.error_code = exc.error_code
                return

            sig = f"{tool_name}:{json.dumps(action.args, sort_keys=True)}"
            seen = state.call_counts.get(sig, 0) + 1
            state.call_counts[sig] = seen
            if seen > self._settings.max_duplicate_tool_calls:
                state.status = "STOPPED_LOOP_LIMIT"
                state.error_code = "DUPLICATE_TOOL_CALL_LIMIT"
                return

            if spec.requires_approval:
                state.pending_action = PendingAction(
                    step_index=state.steps_executed,
                    tool_name=spec.name,
                    args=dict(action.args),
                    risk_level=spec.risk_level,
                )
                state.status = "AWAITING_APPROVAL"
                return

            if state.tool_calls_executed >= state.max_tool_calls:
                state.status = "STOPPED_LOOP_LIMIT"
                state.error_code = "MAX_TOOL_CALLS_EXCEEDED"
                return

            obs = self._execute_with_retry(state, spec, parsed)
            if obs is None:
                return

            state.steps_executed += 1
            state.tool_calls_executed += 1
            with self._lock:
                self._total_tool_calls += 1
            state.trace.append(
                AgentStepTrace(
                    step_index=state.steps_executed - 1,
                    action_type="CALL_TOOL",
                    tool_name=spec.name,
                    args=dict(action.args),
                    observation=obs,
                    status="SUCCEEDED",
                )
            )

            limit = state.interrupt_after_step
            if limit is not None and state.steps_executed >= limit:
                state.status = "INTERRUPTED"
                return

    def _execute_with_retry(
        self, state: AgentRunState, spec: Any, parsed: Any
    ) -> dict[str, Any] | None:
        ctx = ToolExecutionContext(
            tenant_id=state.tenant_id,
            simulate_timeout=state.simulate_tool_timeout,
            simulate_malformed_output=state.simulate_malformed_tool_output,
            timeout_seconds=self._settings.tool_timeout_seconds,
        )
        attempts = self._settings.max_tool_retries + 1
        last_exc: ToolExecutionError | None = None
        for _ in range(attempts):
            try:
                return self._registry.execute_validated(spec, parsed, ctx)
            except ToolExecutionError as exc:
                last_exc = exc
                if not exc.retryable:
                    break
        assert last_exc is not None
        state.trace.append(
            AgentStepTrace(
                step_index=state.steps_executed,
                action_type="CALL_TOOL",
                tool_name=spec.name,
                args=parsed.model_dump(),
                observation={"error": last_exc.message, "attempts": attempts},
                status="FAILED",
            )
        )
        state.steps_executed += 1
        state.status = "FAILED"
        state.error_code = last_exc.error_code
        return None

    def metrics_snapshot(self) -> dict[str, Any]:
        runs = self._store.list_runs()
        counts = {
            "COMPLETED": 0,
            "AWAITING_APPROVAL": 0,
            "REJECTED": 0,
            "INTERRUPTED": 0,
            "STOPPED_LOOP_LIMIT": 0,
            "FAILED": 0,
        }
        for r in runs:
            counts[r.status] = counts.get(r.status, 0) + 1
        with self._lock:
            tool_calls = self._total_tool_calls
        return {
            "planner_available": self._planner.is_available(),
            "registered_tools": len(self._registry.list_tools()),
            "runs_total": len(runs),
            "completed_runs": counts["COMPLETED"],
            "awaiting_approval_runs": counts["AWAITING_APPROVAL"],
            "rejected_runs": counts["REJECTED"],
            "interrupted_runs": counts["INTERRUPTED"],
            "stopped_loop_limit_runs": counts["STOPPED_LOOP_LIMIT"],
            "failed_runs": counts["FAILED"],
            "total_tool_calls": tool_calls,
        }

    def _log_run(self, state: AgentRunState, latency_ms: float) -> None:
        self._logger.info(
            json.dumps(
                {
                    "event": "agent_run_state",
                    "run_id": state.run_id,
                    "tenant_id": state.tenant_id,
                    "status": state.status,
                    "steps_executed": state.steps_executed,
                    "tool_calls_executed": state.tool_calls_executed,
                    "latency_ms": latency_ms,
                }
            )
        )
