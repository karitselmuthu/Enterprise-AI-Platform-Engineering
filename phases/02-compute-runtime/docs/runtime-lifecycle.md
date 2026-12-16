# Runtime Lifecycle — Compute and Runtime

> **Phase:** `02-compute-runtime`

![Process and Container Runtime Lifecycle](diagrams/runtime-lifecycle.svg)

*Interactive source: [runtime-lifecycle.html](diagrams/runtime-lifecycle.html)*

## State Transitions & Probe Behavior

| State | `GET /health` | `GET /ready` | `POST /tasks/execute` | Trigger |
| :--- | :---: | :---: | :---: | :--- |
| `starting` | `200` | `503` | `503` (`RUNTIME_NOT_READY`) | Process booting / startup delay |
| `ready` | `200` | `200` | `200` (or `503` if busy / `504` timeout) | Startup initialization succeeded |
| `draining` | `200` | `503` | `503` (`RUNTIME_DRAINING`) | `SIGTERM` / `SIGINT` or `/runtime/drain` |
| `unhealthy` | `503` | `503` | `503` (`RUNTIME_UNHEALTHY`) | Injected fatal liveness or memory fault |
| `stopped` | `503` | `503` | `503` (`RUNTIME_STOPPED`) | Drain finished / process exiting |
