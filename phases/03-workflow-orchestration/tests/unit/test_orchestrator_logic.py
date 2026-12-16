"""Unit tests for orchestrator state transitions and retry bounds."""

import pytest
from application.models import StartExecutionRequest
from config.settings import WorkflowSettings
from handlers.orchestrator import InvalidTransitionError, WorkflowOrchestrator
from handlers.state_store import ExecutionStore
from handlers.task_handlers import TaskHandlerRegistry


@pytest.mark.unit
def test_happy_path_transitions_in_exact_order(workflow_settings: WorkflowSettings) -> None:
    store = ExecutionStore()
    orch = WorkflowOrchestrator(workflow_settings, store, TaskHandlerRegistry())
    detail = orch.start_execution(
        StartExecutionRequest(
            tenant_id="acme-fin",
            actor_id="u1",
            category="knowledge-query",
            payload={"question": "test"},
        )
    )
    assert detail.status == "SUCCEEDED"
    assert detail.completed_steps == ["receive", "validate", "process", "verify", "complete"]
    assert detail.next_step_index == 5
    assert detail.history[-1].event_type == "WORKFLOW_SUCCEEDED"


@pytest.mark.unit
def test_cannot_resume_terminal_execution(workflow_settings: WorkflowSettings) -> None:
    store = ExecutionStore()
    orch = WorkflowOrchestrator(workflow_settings, store, TaskHandlerRegistry())
    detail = orch.start_execution(
        StartExecutionRequest(
            tenant_id="acme-fin",
            actor_id="u1",
            category="knowledge-query",
            payload={"question": "done"},
        )
    )
    with pytest.raises(InvalidTransitionError):
        orch.resume_execution(detail.execution_id)
