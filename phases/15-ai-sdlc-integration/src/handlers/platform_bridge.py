"""Bridge mounting Phase 14 PlatformRuntime (Phases 01-13) cleanly into Phase 15."""

import importlib.util
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[4]
PHASE_14_SRC = REPO_ROOT / "phases" / "14-platform-integration" / "src"
SHARED_SRC = REPO_ROOT / "shared" / "src"
REF_APP_SRC = REPO_ROOT / "reference-app" / "src"


def _load_phase14_runtime_symbols() -> dict[str, Any]:
    """Import PlatformRuntime and settings from Phase 14 without polluting Phase 15 modules."""
    for p in (str(SHARED_SRC), str(REF_APP_SRC)):
        if p not in sys.path:
            sys.path.insert(0, p)

    saved: dict[str, Any] = {}
    for mod_name in list(sys.modules.keys()):
        if mod_name == "application" or mod_name.startswith("application."):
            saved[mod_name] = sys.modules.pop(mod_name)
        elif mod_name == "config" or mod_name.startswith("config."):
            saved[mod_name] = sys.modules.pop(mod_name)
        elif mod_name == "handlers" or mod_name.startswith("handlers."):
            saved[mod_name] = sys.modules.pop(mod_name)

    sys.path.insert(0, str(PHASE_14_SRC))
    try:
        cfg_spec = importlib.util.spec_from_file_location(
            "config.settings", PHASE_14_SRC / "config" / "settings.py"
        )
        assert cfg_spec and cfg_spec.loader
        cfg_mod = importlib.util.module_from_spec(cfg_spec)
        sys.modules["config.settings"] = cfg_mod
        cfg_spec.loader.exec_module(cfg_mod)

        rt_spec = importlib.util.spec_from_file_location(
            "application.platform_runtime", PHASE_14_SRC / "application" / "platform_runtime.py"
        )
        assert rt_spec and rt_spec.loader
        rt_mod = importlib.util.module_from_spec(rt_spec)
        sys.modules["application.platform_runtime"] = rt_mod
        rt_spec.loader.exec_module(rt_mod)

        return {
            "PlatformRuntime": rt_mod.PlatformRuntime,
            "PlatformExecuteRequest": rt_mod.PlatformExecuteRequest,
            "load_integration_settings": cfg_mod.load_integration_settings,
        }
    finally:
        if sys.path and sys.path[0] == str(PHASE_14_SRC):
            sys.path.pop(0)
        for mod_name in list(sys.modules.keys()):
            if (
                mod_name == "application"
                or mod_name.startswith("application.")
                or mod_name == "config"
                or mod_name.startswith("config.")
                or mod_name == "handlers"
                or mod_name.startswith("handlers.")
            ):
                sys.modules.pop(mod_name, None)
        sys.modules.update(saved)


class PlatformBridge:
    """Lifecycle wrapper giving Phase 15 SDLC stages live access to Phases 01-13 via Phase 14."""

    def __init__(
        self,
        default_workload: str = "ai-sdlc-gate-f",
        *,
        offline_evaluation: bool = False,
    ) -> None:
        self._default_workload = default_workload
        self._offline_evaluation = offline_evaluation
        self._request_type: Any = None
        self._runtime: Any = None
        self._gw_settings: Any = None
        self._issue_jwt: Any = None
        self._started = False

    @property
    def clients(self) -> dict[str, Any]:
        return self._runtime.clients if self._runtime else {}

    @property
    def runtime(self) -> Any:
        return self._runtime

    def start(self) -> None:
        if self._started:
            return
        symbols = _load_phase14_runtime_symbols()
        settings = symbols["load_integration_settings"](
            env_overrides={
                "PLATFORM_DEFAULT_WORKLOAD": self._default_workload,
                "PLATFORM_OFFLINE_EVALUATION": str(self._offline_evaluation),
            }
        )
        self._runtime = symbols["PlatformRuntime"](settings=settings)
        self._request_type = symbols["PlatformExecuteRequest"]
        self._runtime.start()
        self._gw_settings = self._runtime._gw_settings
        self._issue_jwt = self._runtime._issue_jwt

        # Seed SDLC engineering standards alongside Phase 14 Gold SLA document in Phase 07 RAG
        self.clients["07"].post(
            "/documents/ingest",
            json={
                "tenant_id": settings.default_tenant_id,
                "doc_id": "sdlc-engineering-standards",
                "title": "Enterprise AI SDLC Gate F Standards",
                "content_type": "text/markdown",
                "content": (
                    "# AI SDLC Gate F Standards\n"
                    "All agentic software changes require triage readiness >= 80, deterministic "
                    "ordering via ordering.py, QA evaluation >= 0.70, PII redaction, "
                    "and DR snapshotting."
                ),
                "classification": "internal",
            },
        )
        self._started = True

    def stop(self) -> None:
        if self._runtime:
            self._runtime.stop()
        self._started = False

    def execute(self, fields: dict[str, Any]) -> Any:
        """Run one full Phase 14 request, starting the platform on first use."""
        self.start()
        return self._runtime.execute(self._request_type(**fields))

    def issue_jwt(self, *, tenant_id: str, actor_id: str, role: str) -> str:
        return self._issue_jwt(
            self._gw_settings,
            subject=actor_id,
            tenant_id=tenant_id,
            role=role,
            scopes=["requests:submit", "requests:validate"],
        )

    def toggle_fault(self, *, target_phase: str, fault_active: bool) -> dict[str, Any]:
        return self._runtime.toggle_fault(target_phase=target_phase, fault_active=fault_active)
