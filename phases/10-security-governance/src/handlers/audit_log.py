"""Security audit trail that survives restarts and reaches container logs."""

import json
from collections import deque
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Any

from platform_shared.logging import get_logger

LOGGER = get_logger("10-security-governance.audit")


class AuditWriteError(RuntimeError):
    """Raised when a security decision cannot be written to the audit file."""


class AuditTrail:
    """Writes each decision to stdout logs and, when a path is set, to an append-only file."""

    def __init__(self, path: str = "", *, recent_limit: int = 500) -> None:
        self._path = Path(path) if path else None
        self._lock = Lock()
        self._recent: deque[dict[str, Any]] = deque(maxlen=recent_limit)
        if self._path is not None and self._path.exists():
            self._reload()

    def _reload(self) -> None:
        assert self._path is not None
        with self._path.open(encoding="utf-8") as handle:
            for line in handle:
                try:
                    self._recent.append(json.loads(line))
                except json.JSONDecodeError:
                    # A crash can leave one partial line; keep the readable entries.
                    LOGGER.warning("Skipped an unreadable audit line")

    def record(self, entry: dict[str, Any]) -> None:
        """Store one decision, raising AuditWriteError if the file cannot be written."""
        stamped = {"recorded_at": datetime.now(UTC).isoformat(), **entry}
        line = json.dumps(stamped, default=str)
        with self._lock:
            if self._path is not None:
                try:
                    self._path.parent.mkdir(parents=True, exist_ok=True)
                    with self._path.open("a", encoding="utf-8") as handle:
                        handle.write(line + "\n")
                except OSError as exc:
                    raise AuditWriteError(f"Audit write failed: {type(exc).__name__}") from exc
            self._recent.append(stamped)
        LOGGER.info(line)

    def recent(self) -> list[dict[str, Any]]:
        """Return the most recent decisions, oldest first."""
        with self._lock:
            return list(self._recent)
