"""Graceful shutdown controller for SIGTERM / SIGINT draining."""

import signal
from typing import Any

from application.lifecycle import RuntimeLifecycle
from config.settings import RuntimeSettings

from handlers.telemetry import RuntimeTelemetry


class ShutdownController:
    """Coordinates readiness drop, in-flight draining, and clean process stop."""

    def __init__(
        self,
        settings: RuntimeSettings,
        lifecycle: RuntimeLifecycle,
        telemetry: RuntimeTelemetry,
    ) -> None:
        self._settings = settings
        self._lifecycle = lifecycle
        self._telemetry = telemetry

    def initiate_shutdown(self, reason: str = "SIGTERM") -> bool:
        """Transition to draining, wait for in-flight tasks, and mark stopped."""
        self._lifecycle.begin_drain(reason=reason)
        drained = self._lifecycle.wait_until_drained(self._settings.shutdown_grace_seconds)
        self._lifecycle.mark_stopped(graceful=drained)
        self._telemetry.emit(
            "INFO" if drained else "WARNING",
            "shutdown_completed",
            reason=reason,
            graceful=drained,
        )
        return drained

    def install_signal_handlers(self) -> None:
        """Register SIGTERM/SIGINT hooks when running on the main thread."""

        def _on_signal(signum: int, _frame: Any) -> None:
            sig_name = signal.Signals(signum).name
            self.initiate_shutdown(reason=sig_name)

        try:
            signal.signal(signal.SIGTERM, _on_signal)
            signal.signal(signal.SIGINT, _on_signal)
        except ValueError:
            # Non-main thread (e.g. FastAPI TestClient worker thread)
            pass
