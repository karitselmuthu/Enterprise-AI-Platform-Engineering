# Step 08 — Integration Code Design (`14-platform-integration`)

- **`src/config/settings.py`:** `PlatformIntegrationSettings`, `PhaseSettings` (preserved alias for `test_smoke.py`), `IntegrationConfigError`, and `load_integration_settings()` reading `config/integration-targets.yaml` + `PLATFORM_*` env overrides.
- **`src/handlers/phase_loader.py`:** Isolated module loader importing `create_*_app` and `load_*_settings` from each phase directory (`01`–`13`) cleanly without `application.*` / `config.*` module cache collisions.
- **`src/application/models.py`:** Pydantic schemas (`PlatformExecuteRequest`, `PlatformExecuteResponse`, `PlatformHealthSummary`, `InjectPlatformFaultRequest`) with Swagger `json_schema_extra` examples.
- **`src/application/platform_runtime.py`:** `PlatformRuntime` orchestrating the Gate E lifecycle (`01 -> 10 -> 03 -> 02 -> 04/05/06 -> 07 -> 08 -> 09 -> 10 -> 11 -> 12 -> 13`), opening all 13 phase clients cleanly on startup and closing them safely on teardown.
- **`src/application/router.py` & `src/application/main.py`:** Exposes FastAPI routes on `:8014` (`/health`, `/ready`, `/platform/execute`, `/platform/status`, `/platform/faults/toggle`).
