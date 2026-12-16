"""Structured JSON telemetry and process RSS memory measurement."""

import json
import logging
import os
import resource
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any


def get_rss_memory_mb() -> float:
    """Return current process resident set size (RSS) in megabytes."""
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS reports ru_maxrss in bytes; Linux reports kilobytes
    divisor = (1024 * 1024) if sys.platform == "darwin" else 1024
    return round(usage / divisor, 2)


class RuntimeTelemetry:
    """Structured JSON logger for Phase 02 lifecycle and task events."""

    def __init__(
        self,
        instance_id: str,
        sink: Callable[[str], None] | None = None,
    ) -> None:
        self.instance_id = instance_id
        self._sink = sink
        self._logger = logging.getLogger("phase02.runtime")
        if not self._logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter("%(message)s"))
            self._logger.addHandler(handler)
        self._logger.setLevel(logging.INFO)
        self._logger.propagate = False

    def emit(self, level: str, event: str, **fields: Any) -> dict[str, Any]:
        """Emit a single structured JSON event."""
        record = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": level.upper(),
            "pid": os.getpid(),
            "instance_id": self.instance_id,
            "event": event,
            **fields,
        }
        line = json.dumps(record, default=str)
        if self._sink is not None:
            self._sink(line)
        else:
            log_fn = getattr(self._logger, level.lower(), self._logger.info)
            log_fn(line)
        return record
