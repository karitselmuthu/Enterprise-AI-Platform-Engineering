# Step 08 — Development Sequence (`14-platform-integration`)

1. `src/config/settings.py` — Validated YAML + `PLATFORM_*` config.
2. `src/handlers/phase_loader.py` — Isolated loader for phases `01`–`13`.
3. `src/application/models.py` — Gate E API contracts & Swagger examples.
4. `src/application/platform_runtime.py` — Unified `01`–`13` composition & fault toggles.
5. `src/application/router.py` & `src/application/main.py` — FastAPI service (`:8014`).
6. `LOCAL_TESTING.md`, hardened `Dockerfile`, `docker-compose.yaml`, `infrastructure/terraform/main.tf`, executable `scripts/`.
7. Gate E fixtures & automated `unit`, `integration`, `negative`, `edge_cases`, `failure_injection`, `failover`, `recovery`, `performance`, and `security` suites.
