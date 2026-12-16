"""Unit tests for structured JSON runtime telemetry and RSS memory probe."""

import json

import pytest
from handlers.telemetry import RuntimeTelemetry, get_rss_memory_mb


@pytest.mark.unit
def test_telemetry_emits_structured_json_and_rss_positive() -> None:
    lines: list[str] = []
    telemetry = RuntimeTelemetry(instance_id="rt-tel-1", sink=lines.append)
    telemetry.emit("INFO", "task_completed", task_id="t-1", duration_ms=1.25)

    assert len(lines) == 1
    parsed = json.loads(lines[0])
    assert parsed["instance_id"] == "rt-tel-1"
    assert parsed["event"] == "task_completed"
    assert parsed["task_id"] == "t-1"
    assert get_rss_memory_mb() > 0.0
