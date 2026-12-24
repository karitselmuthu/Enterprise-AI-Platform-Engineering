"""Unit tests for CloudWatch and X-Ray export and the failed-evaluation review queue."""

import json
from dataclasses import replace
from typing import Any

import pytest
from application.evaluator import EvaluationService
from application.main import create_observability_app
from application.models import EvaluationRequest, TraceEventRequest
from application.telemetry import TelemetryService
from botocore.exceptions import EndpointConnectionError
from config.settings import (
    ObservabilityConfigError,
    ObservabilitySettings,
    load_observability_settings,
)
from fastapi.testclient import TestClient
from handlers.aws_exporter import AwsTelemetryExporter


class FakeAws:
    """Stands in for both the CloudWatch and X-Ray clients."""

    def __init__(self, *, fail: bool = False, reject: bool = False) -> None:
        self.fail, self.reject = fail, reject
        self.metrics: list[dict[str, Any]] = []
        self.segments: list[dict[str, Any]] = []

    def put_metric_data(self, *, Namespace: str, MetricData: list[dict[str, Any]]) -> None:
        if self.fail:
            raise EndpointConnectionError(endpoint_url="https://monitoring")
        assert Namespace == "EAIPE/Phase11"
        self.metrics.extend(MetricData)

    def put_trace_segments(self, *, TraceSegmentDocuments: list[str]) -> dict[str, Any]:
        self.segments.extend(json.loads(doc) for doc in TraceSegmentDocuments)
        return {"UnprocessedTraceSegments": [{"Id": "x"}] if self.reject else []}


def _exporter(aws: FakeAws) -> AwsTelemetryExporter:
    return AwsTelemetryExporter(cloudwatch=aws, xray=aws, namespace="EAIPE/Phase11")


def _event(operation: str, status: str, latency: float, offset: float, parent: str | None):
    return TraceEventRequest(
        correlation_id="corr-1",
        layer="14-platform-integration",
        operation=operation,
        status=status,
        latency_ms=latency,
        start_offset_ms=offset,
        attributes={"parent_operation": parent, "authorization": "Bearer abc"},
    )


REQUEST = [
    _event("platform.execute", "ERROR", 100.0, 0.0, None),
    _event("inference.complete", "ERROR", 40.0, 50.0, "platform.execute"),
]


@pytest.mark.unit
def test_request_becomes_one_xray_trace_with_timed_steps(
    default_settings: ObservabilitySettings,
) -> None:
    aws = FakeAws()
    exporter = _exporter(aws)
    TelemetryService(default_settings, exporter).record_request(REQUEST)
    exporter.close()

    (segment,) = aws.segments
    assert segment["trace_id"].split("-")[1] == f"{int(segment['start_time']):08x}"
    assert segment["fault"] is True and segment["annotations"]["correlation_id"] == "corr-1"
    (step,) = segment["subsegments"]
    assert step["start_time"] - segment["start_time"] == pytest.approx(0.05, abs=1e-3)
    assert step["end_time"] - step["start_time"] == pytest.approx(0.04, abs=1e-3)
    assert "abc" not in json.dumps(segment)
    values = {m["MetricName"]: m["Value"] for m in aws.metrics}
    assert values == {"RequestLatency": 100.0, "RequestErrors": 1.0}


@pytest.mark.unit
def test_buffered_requests_are_exported_only_after_recovery(
    default_settings: ObservabilitySettings,
) -> None:
    aws = FakeAws()
    exporter = _exporter(aws)
    service = TelemetryService(default_settings, exporter)
    service.exporter_outage = True
    service.record_request(REQUEST)
    assert service.exporter.stats()["sent"] == 0
    service.exporter_outage = False
    assert service.flush_buffer() == 2
    exporter.close()
    assert len(aws.segments) == 1 and len(aws.segments[0]["subsegments"]) == 1


@pytest.mark.unit
@pytest.mark.parametrize("aws", [FakeAws(fail=True), FakeAws(reject=True)])
def test_aws_failures_are_counted_and_never_reach_the_caller(
    default_settings: ObservabilitySettings, aws: FakeAws
) -> None:
    exporter = _exporter(aws)
    TelemetryService(default_settings, exporter).record_request(REQUEST)
    exporter.close()
    assert exporter.stats() == {"sent": 1, "failed": 1, "dropped": 0}


@pytest.mark.unit
def test_failed_evaluation_feeds_the_alarm_metric(
    default_settings: ObservabilitySettings, monkeypatch: pytest.MonkeyPatch
) -> None:
    aws = FakeAws()
    monkeypatch.setattr(
        AwsTelemetryExporter, "from_settings", classmethod(lambda _cls, _s: _exporter(aws))
    )
    with TestClient(create_observability_app(default_settings)) as client:
        body = {"correlation_id": "c1", "prompt_version": "prompt-v1.2", "answer_text": "No"}
        client.post("/evaluations/run", json={**body, "grounded": False})
    regressions = [m for m in aws.metrics if m["MetricName"] == "EvalRegressions"]
    assert [m["Value"] for m in regressions] == [1.0]
    assert "Dimensions" not in regressions[0]


@pytest.mark.unit
def test_review_queue_keeps_only_failures_with_personal_data_masked(
    default_settings: ObservabilitySettings,
) -> None:
    service = EvaluationService(default_settings)
    good = EvaluationRequest(
        correlation_id="c1", prompt_version="prompt-v1.2", answer_text="A complete, sourced answer."
    )
    service.evaluate(good)
    service.evaluate(
        good.model_copy(
            update={
                "correlation_id": "c2",
                "question_text": "Call 9876543210",
                "answer_text": "Ask a@b.com",
                "grounded": False,
            }
        )
    )
    (case,) = service.review_queue
    assert case.correlation_id == "c2"
    assert "9876543210" not in case.question and "a@b.com" not in case.answer


@pytest.mark.unit
def test_export_is_off_by_default_and_unknown_modes_are_refused(
    default_settings: ObservabilitySettings,
) -> None:
    assert AwsTelemetryExporter.from_settings(default_settings) is None
    with pytest.raises(ObservabilityConfigError):
        load_observability_settings(env_overrides={"OBS_EXPORT_MODE": "cloud"})
    assert replace(default_settings, export_mode="aws").export_mode == "aws"
