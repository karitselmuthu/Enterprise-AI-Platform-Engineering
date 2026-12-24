# Local Testing Guide — Phase 11 (`11-observability-agentops`)

## 1. Safe Execution Order

1. `GET /health` -> `{"status": "healthy"}`
2. `GET /ready` -> `{"status": "ready"}`
3. `POST /telemetry/traces` -> ingest span with `correlation_id` and test redaction of sensitive `attributes`.
4. `POST /evaluations/run` -> evaluate AI response quality with `prompt_version` (`prompt-v1.0 | prompt-v1.1 | prompt-v1.2`).
5. `GET /telemetry/traces?correlation_id=...` -> query correlated trace spans.
6. `GET /metrics` -> inspect counts, P95 latency, buffer depth, and regression counters.
7. `GET /evaluations/review-queue` -> failed evaluations, with personal data masked, to review for the Phase 15 golden set.
8. `POST /telemetry/exporter/toggle` -> **(Fault Injection)** set `{"exporter_outage": true}`, ingest spans (observe `buffered=true`), then restore `false` to flush cleanly.

## 2. Environment Overrides (`OBS_*`)

- `OBS_PORT` (default `8011`)
- `OBS_BUFFER_MAX_EVENTS` (default `1000`)
- `OBS_MIN_EVAL_SCORE` (default `0.75`)
- `OBS_MAX_EVAL_LATENCY_MS` (default `1000.0`)
- `OBS_EXPORT_MODE` (`off` | `aws` | `localstack`, default `off`): sends `RequestLatency`, `RequestErrors`, `EvalScore` and `EvalRegressions` to CloudWatch and one trace per request to X-Ray. Attach the Terraform policy `telemetry_export` to the service role first.
- `OBS_METRIC_NAMESPACE` (default `EAIPE/Phase11`, which is also what the alarm watches)

## 3. Commands

```bash
./phases/11-observability-agentops/scripts/run-local.sh
./phases/11-observability-agentops/scripts/smoke-test.sh
./phases/11-observability-agentops/scripts/validate.sh
```
