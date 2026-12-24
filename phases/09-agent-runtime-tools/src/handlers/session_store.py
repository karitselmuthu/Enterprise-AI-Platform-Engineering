"""Session state store and optional DynamoDB adapter for Phase 09 agent runs."""

import json
from dataclasses import dataclass, field
from threading import Lock
from typing import Any

import boto3
from application.models import (
    AgentRunResponse,
    AgentStepTrace,
    PendingAction,
    PlannedAction,
    RunStatus,
)
from config.settings import AgentRuntimeSettings


@dataclass
class AgentRunState:
    """Mutable persisted state of an agent run supporting pause, interrupt, and resume."""

    run_id: str
    tenant_id: str
    goal: str
    status: RunStatus
    max_steps: int
    max_tool_calls: int
    planned_steps: list[PlannedAction] | None = None
    simulate_tool_timeout: bool = False
    simulate_malformed_tool_output: bool = False
    interrupt_after_step: int | None = None
    allowed_tools: frozenset[str] | None = None
    steps_executed: int = 0
    tool_calls_executed: int = 0
    final_answer: str | None = None
    pending_action: PendingAction | None = None
    error_code: str | None = None
    trace: list[AgentStepTrace] = field(default_factory=list)
    call_counts: dict[str, int] = field(default_factory=dict)
    created_ms: float = 0.0

    def to_response(self, latency_ms: float) -> AgentRunResponse:
        return AgentRunResponse(
            run_id=self.run_id,
            tenant_id=self.tenant_id,
            goal=self.goal,
            status=self.status,
            steps_executed=self.steps_executed,
            tool_calls_executed=self.tool_calls_executed,
            final_answer=self.final_answer,
            pending_action=self.pending_action,
            error_code=self.error_code,
            trace=list(self.trace),
            latency_ms=latency_ms,
        )


class AgentSessionStore:
    """Thread-safe session checkpoint store with optional DynamoDB mirroring."""

    def __init__(
        self,
        settings: AgentRuntimeSettings,
        ddb_client: Any | None = None,
    ) -> None:
        self._settings = settings
        self._ddb_client = ddb_client
        self._lock = Lock()
        self._runs: dict[str, AgentRunState] = {}

    def save(self, state: AgentRunState) -> None:
        with self._lock:
            self._runs[state.run_id] = state
        if self._ddb_client is not None:
            self._ddb_client.put_item(
                TableName=self._settings.dynamodb_table_name,
                Item={
                    "run_id": {"S": state.run_id},
                    "tenant_id": {"S": state.tenant_id},
                    "status": {"S": state.status},
                    "steps_executed": {"N": str(state.steps_executed)},
                    "trace_json": {"S": json.dumps([t.model_dump() for t in state.trace])},
                },
            )

    def get(self, run_id: str) -> AgentRunState | None:
        with self._lock:
            return self._runs.get(run_id)

    def list_runs(self) -> list[AgentRunState]:
        with self._lock:
            return list(self._runs.values())

    @staticmethod
    def create_boto3_client(settings: AgentRuntimeSettings) -> Any:
        is_local = settings.environment in {"local", "localstack"}
        endpoint = settings.localstack_endpoint if is_local else None
        return boto3.client("dynamodb", region_name=settings.aws_region, endpoint_url=endpoint)
