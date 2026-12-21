# Step 08 — Code Design (`11-observability-agentops`)

1. `src/config/settings.py` — `ObservabilitySettings`, `PhaseSettings`, `ObservabilityConfigError`, `load_observability_settings`.
2. `src/handlers/redactor.py` — `sanitize_attributes` removing credentials/PII before span storage.
3. `src/application/models.py` — Pydantic request/response schemas with Swagger examples.
4. `src/application/telemetry.py` — `TelemetryService` tracking spans, metrics, exporter outage buffer & flush.
5. `src/application/evaluator.py` — `EvaluationService` scoring AI runs and detecting prompt regressions.
6. `src/application/router.py` & `main.py` — FastAPI API (`:8011`) + `ObservabilityContainer`.
