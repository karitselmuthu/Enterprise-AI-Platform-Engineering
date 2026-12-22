# Step 08 — Integration Code Design (`15-ai-sdlc-integration`)

| File | Responsibility | Key Inputs / Dependencies | Failure Behavior |
| :--- | :--- | :--- | :--- |
| `src/config/settings.py` | Load YAML (`config/sdlc-targets.yaml`) & `SDLC_*` env overrides; expose `AiSdlcSettings` & `PhaseSettings` alias | `PyYAML`, `os.environ` | Raises `AiSdlcConfigError` on invalid port/bounds/eval score |
| `src/application/ordering.py` | Deterministic Work Intake ordering (`cycles`, `reorder`, `apply`) for Step 3 `prioritize` | `table`, `ids`, `status`, `deps` | Returns `(None, [])` on empty/unjudgeable rows so repair handles missing/invalid IDs cleanly |
| `src/application/triage_service.py` | `import` (SHA-256 hashed register) -> `readiness` (fixed scoring) -> `prioritize` (`ordering.py`) -> `scope` (hash tamper check) | Issue items, optional SRE follow-ups, draft rows | Rejects tampered register (`REGISTER_TAMPERED`); sets `repair_needed=True` only for non-ordering errors |
| `src/handlers/platform_bridge.py` | Mounts Phase `14` `PlatformRuntime` (`01`–`13`) dynamically into isolated namespace & exposes layer calls | `phases/14-platform-integration/src/` | Fails fast with `RuntimeError` if Phase `14` / `01`–`13` paths are missing |
| `src/application/sdlc_orchestrator.py` | Executes 6-stage `triage -> architect -> coder -> qa -> release -> sre` closed loop + fault injection & recovery | `TriageService`, `PlatformBridge`, `AiSdlcSettings` | Blocks unready/injected triage (`10`), blocks release on QA regression (`11`), policy outage (`10`), or FinOps budget (`13`), pauses on approval (`09`), records SRE feedback (`05`) |
| `src/application/models.py` | Strict Pydantic v2 contracts with Swagger `json_schema_extra` examples | `pydantic` | `422` validation error on out-of-range inputs |
| `src/application/router.py` & `main.py` | FastAPI (:8015) routes (`/health`, `/ready`, `/sdlc/triage/run`, `/sdlc/pipeline/execute`, `/sdlc/sre/incident-review`, `/sdlc/status`, `/sdlc/faults/toggle`) | `SdlcOrchestrator`, lifespan container | Clean shutdown on lifespan exit releasing all 13 mounted layer clients |
