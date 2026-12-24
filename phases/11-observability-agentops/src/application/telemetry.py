"""Correlated trace ingestion, exporter outage buffering, and metric aggregation."""

import statistics
import uuid
from collections import deque
from typing import Any

from config.settings import ObservabilitySettings
from handlers.aws_exporter import AwsTelemetryExporter
from handlers.redactor import sanitize_attributes

from application.models import TraceEventRequest, TraceRecord


class TelemetryService:
    """Collects redacted traces/metrics with bounded buffering on exporter outage."""

    def __init__(
        self,
        settings: ObservabilitySettings,
        exporter: AwsTelemetryExporter | None = None,
    ) -> None:
        self.settings = settings
        self.exporter = exporter
        self.exporter_outage = False
        self._exported: deque[TraceRecord] = deque(maxlen=5000)
        self._buffer: deque[TraceRecord] = deque(maxlen=settings.buffer_max_events)
        self._dropped_count = 0
        self._latencies_ms: deque[float] = deque(maxlen=1000)
        self._layer_counts: dict[str, int] = {}
        self._error_count = 0

    def record_request(self, events: list[TraceEventRequest]) -> list[TraceRecord]:
        """Record spans that arrived together and export them as one trace per request."""
        records = [self._record(event) for event in events]
        self._export([record for record in records if not record.buffered])
        return records

    def record_trace(self, req: TraceEventRequest) -> TraceRecord:
        """Record and export a single span."""
        return self.record_request([req])[0]

    def _export(self, records: list[TraceRecord]) -> None:
        if self.exporter is None:
            return
        by_request: dict[str, list[TraceRecord]] = {}
        for record in records:
            by_request.setdefault(record.correlation_id, []).append(record)
        for group in by_request.values():
            self.exporter.export_request(group)

    def _record(self, req: TraceEventRequest) -> TraceRecord:
        """Sanitize attributes and either store the span or buffer it during an outage."""
        clean_attrs = sanitize_attributes(req.attributes)
        trace_id = f"xray-1-{uuid.uuid4().hex[:12]}"
        self._layer_counts[req.layer] = self._layer_counts.get(req.layer, 0) + 1
        # Child steps are kept as spans, but only whole requests count towards P95 and errors.
        if not req.attributes.get("parent_operation"):
            self._latencies_ms.append(req.latency_ms)
            if req.status == "ERROR":
                self._error_count += 1

        if self.exporter_outage:
            if len(self._buffer) == self.settings.buffer_max_events:
                self._dropped_count += 1
            record = TraceRecord(
                trace_id=trace_id,
                correlation_id=req.correlation_id,
                layer=req.layer,
                operation=req.operation,
                status=req.status,
                latency_ms=req.latency_ms,
                start_offset_ms=req.start_offset_ms,
                prompt_version=req.prompt_version,
                model_id=req.model_id,
                attributes=clean_attrs,
                buffered=True,
            )
            self._buffer.append(record)
            return record

        record = TraceRecord(
            trace_id=trace_id,
            correlation_id=req.correlation_id,
            layer=req.layer,
            operation=req.operation,
            status=req.status,
            latency_ms=req.latency_ms,
            start_offset_ms=req.start_offset_ms,
            prompt_version=req.prompt_version,
            model_id=req.model_id,
            attributes=clean_attrs,
            buffered=False,
        )
        self._exported.append(record)
        return record

    def flush_buffer(self) -> int:
        """Flush buffered spans once exporter recovers."""
        if self.exporter_outage:
            return 0
        flushed = [item.model_copy(update={"buffered": False}) for item in self._buffer]
        self._buffer.clear()
        self._exported.extend(flushed)
        self._export(flushed)
        return len(flushed)

    def query_traces(self, *, correlation_id: str | None = None) -> list[dict[str, Any]]:
        """Query exported spans, optionally filtered by correlation_id."""
        items = list(self._exported)
        if correlation_id:
            items = [item for item in items if item.correlation_id == correlation_id]
        return [item.model_dump() for item in items]

    def summary_metrics(self, *, eval_count: int = 0, regression_count: int = 0) -> dict[str, Any]:
        """Compute operational latency and buffer telemetry metrics."""
        lat_list = list(self._latencies_ms)
        if len(lat_list) >= 20:
            p95_ms = round(statistics.quantiles(lat_list, n=20)[18], 3)
        elif lat_list:
            p95_ms = round(max(lat_list), 3)
        else:
            p95_ms = 0.0

        return {
            "exported_count": len(self._exported),
            "buffered_count": len(self._buffer),
            "dropped_count": self._dropped_count,
            "error_count": self._error_count,
            "exporter_outage": self.exporter_outage,
            "p95_latency_ms": p95_ms,
            "layer_counts": dict(self._layer_counts),
            "eval_count": eval_count,
            "regression_count": regression_count,
            "aws_export": self.exporter.stats() if self.exporter else None,
        }
