# Code Design — Compute and Runtime

> **Phase:** `02-compute-runtime`

## Module Design Overview

| File | Role | Inputs & Outputs | Dependencies | Failure Behavior |
| :--- | :--- | :--- | :--- | :--- |
| `src/config/settings.py` | Load & validate runtime config | YAML + env → `RuntimeSettings` | `pyyaml`, `os` | Raises `RuntimeConfigError` on invalid bounds |
| `src/application/models.py` | Typed runtime & task contracts | JSON ↔ `TaskRequest`, `TaskResult`, `ProbeStatus`, `RuntimeStatus` | `pydantic`, `platform_shared` | Pydantic `422` validation errors |
| `src/handlers/telemetry.py` | Structured JSON lifecycle logs & RSS check | Events/fields → JSON stdout + `rss_mb()` | `json`, `resource` | Never leaks secrets; resilient formatting |
| `src/application/lifecycle.py` | Thread-safe runtime state & in-flight counter | State transitions + `in_flight` count | `threading`, `telemetry` | Refuses work outside `ready`; tracks drain completion |
| `src/handlers/task_runner.py` | Bounded concurrent task execution | `TaskRequest` → `TaskResult` | `reference_app`, `lifecycle`, `threading.Semaphore` | `503` if busy/draining/unhealthy; `504` on timeout |
| `src/handlers/shutdown.py` | `SIGTERM`/`SIGINT` graceful drain handler | OS signal → drain loop → exit state | `signal`, `lifecycle`, `telemetry` | Bounded by `shutdown_grace_seconds` |
| `src/application/router.py` | HTTP probes & task execution routes | HTTP → `200`/`503`/`504` JSON | `fastapi`, `lifecycle`, `task_runner` | Standardized JSON error envelopes |
| `src/application/main.py` | App factory, lifespan, signal hooks | `RuntimeSettings` → `FastAPI` app | `router`, `shutdown`, `lifecycle` | Aborts startup on `RuntimeConfigError` |
