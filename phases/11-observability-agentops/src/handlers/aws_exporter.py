"""Background export of request metrics and traces to CloudWatch and X-Ray."""

import json
import secrets
import time
from queue import Empty, Full, Queue
from threading import Lock, Thread
from typing import Any

import boto3
from application.models import EvaluationResult, TraceRecord
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from config.settings import ObservabilitySettings
from platform_shared.logging import get_logger

LOGGER = get_logger("11-observability-agentops.exporter")
_STOP = object()


def build_segment(records: list[TraceRecord]) -> dict[str, Any]:
    """Turn one request and its steps into an X-Ray segment with subsegments."""
    root = next((r for r in records if not r.attributes.get("parent_operation")), records[0])
    end = root.recorded_at
    start = end - root.latency_ms / 1000.0
    segment: dict[str, Any] = {
        "name": "eaipe-platform",
        "id": secrets.token_hex(8),
        "trace_id": f"1-{int(start):08x}-{secrets.token_hex(12)}",
        "start_time": start,
        "end_time": end,
        "annotations": {
            "correlation_id": root.correlation_id,
            "operation": root.operation,
            "status": root.status,
            "prompt_version": root.prompt_version,
            **({"model_id": root.model_id} if root.model_id else {}),
        },
        **_status_flags(root.status),
    }
    children = [r for r in records if r is not root]
    if children:
        segment["subsegments"] = [_subsegment(r, start) for r in children]
    return segment


def _subsegment(record: TraceRecord, request_start: float) -> dict[str, Any]:
    start = request_start + (record.start_offset_ms or 0.0) / 1000.0
    return {
        "name": f"{record.layer}/{record.operation}",
        "id": secrets.token_hex(8),
        "start_time": start,
        "end_time": start + record.latency_ms / 1000.0,
        "annotations": {"status": record.status},
        **_status_flags(record.status),
    }


def _status_flags(status: str) -> dict[str, bool]:
    """X-Ray uses error for refused requests and fault for failures on our side."""
    return {"DENIED": {"error": True}, "ERROR": {"fault": True}}.get(status, {})


class AwsTelemetryExporter:
    """Sends telemetry from a worker thread, so AWS never slows or breaks a request."""

    def __init__(
        self,
        *,
        cloudwatch: Any,
        xray: Any,
        namespace: str,
        max_queue: int = 1000,
    ) -> None:
        self._cloudwatch = cloudwatch
        self._xray = xray
        self._namespace = namespace
        self._queue: Queue[Any] = Queue(maxsize=max_queue)
        self._lock = Lock()
        self._counts = {"sent": 0, "failed": 0, "dropped": 0}
        self._worker = Thread(target=self._run, name="aws-telemetry-exporter", daemon=True)
        self._worker.start()

    @classmethod
    def from_settings(cls, settings: ObservabilitySettings) -> "AwsTelemetryExporter | None":
        """Build the exporter, or return None when export is off."""
        if settings.export_mode == "off":
            return None
        kwargs: dict[str, Any] = {
            "region_name": settings.aws_region,
            "config": Config(connect_timeout=2, read_timeout=5, retries={"max_attempts": 3}),
        }
        if settings.export_mode == "localstack":
            kwargs.update(
                endpoint_url=settings.localstack_endpoint,
                aws_access_key_id="test",
                aws_secret_access_key="test",  # noqa: S106
            )
        return cls(
            cloudwatch=boto3.client("cloudwatch", **kwargs),
            xray=boto3.client("xray", **kwargs),
            namespace=settings.metric_namespace,
        )

    def export_request(self, records: list[TraceRecord]) -> None:
        """Queue the trace, latency, and error metrics of one request."""
        if not records:
            return
        root = next((r for r in records if not r.attributes.get("parent_operation")), None)
        self._put(("trace", build_segment(records)))
        if root is not None:
            self._put(
                (
                    "metrics",
                    [
                        _metric("RequestLatency", root.latency_ms, "Milliseconds"),
                        _metric("RequestErrors", float(root.status == "ERROR"), "Count"),
                    ],
                )
            )

    def export_evaluation(self, result: EvaluationResult) -> None:
        """Queue the metric that the evaluation regression alarm watches."""
        self._put(
            (
                "metrics",
                [
                    _metric("EvalRegressions", float(result.regression_detected), "Count"),
                    _metric("EvalScore", result.eval_score, "None"),
                ],
            )
        )

    def stats(self) -> dict[str, int]:
        """Return sent, failed, and dropped counts."""
        with self._lock:
            return dict(self._counts)

    def close(self, timeout_seconds: float = 10.0) -> None:
        """Send what is queued, then stop the worker."""
        try:
            self._queue.put(_STOP, timeout=timeout_seconds)
        except Full:
            return
        self._worker.join(timeout=timeout_seconds)

    def _put(self, item: Any) -> None:
        try:
            self._queue.put_nowait(item)
        except Full:
            self._count("dropped")

    def _count(self, key: str) -> None:
        with self._lock:
            self._counts[key] += 1

    def _run(self) -> None:
        while True:
            try:
                item = self._queue.get(timeout=1.0)
            except Empty:
                continue
            if item is _STOP:
                return
            kind, body = item
            try:
                if kind == "trace":
                    self._send_trace(body)
                else:
                    self._cloudwatch.put_metric_data(Namespace=self._namespace, MetricData=body)
                self._count("sent")
            except (ClientError, BotoCoreError, RuntimeError) as exc:
                self._count("failed")
                LOGGER.warning(f"Telemetry export failed: kind={kind} error={type(exc).__name__}")

    def _send_trace(self, segment: dict[str, Any]) -> None:
        resp = self._xray.put_trace_segments(TraceSegmentDocuments=[json.dumps(segment)])
        # X-Ray answers 200 even when it rejects a segment.
        if resp.get("UnprocessedTraceSegments"):
            raise RuntimeError("X-Ray rejected the segment")


def _metric(name: str, value: float, unit: str) -> dict[str, Any]:
    # No dimensions: the Terraform alarm watches the metric without any.
    return {"MetricName": name, "Value": value, "Unit": unit, "Timestamp": time.time()}
