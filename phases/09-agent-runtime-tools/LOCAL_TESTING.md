# Local Testing Guide — Phase 09 (Agent Runtime & Tool Execution)

Standalone instructions and **input parameter reference** for testing Phase 09 on an **8 GB RAM Mac**.

> **Safe Swagger UI execution order (`http://127.0.0.1:8009/docs`):**
> 1. Run `GET /health`, `GET /ready`, and `GET /tools`.
> 2. Submit a multi-tool goal via `POST /agent/runs` (`"Check ticket INC-1042 and compute SLA credit"` -> runs `lookup_ticket` + `calculate_sla_credit`, completes cleanly).
> 3. Submit a consequential goal (`"Scale inference-api to 4 replicas"`) -> pauses in `AWAITING_APPROVAL` with `pending_action`.
> 4. Call `POST /agent/runs/{run_id}/approve` with `"approved": true` -> executes `scale_service_replicas` and transitions to `COMPLETED`.
> 5. If toggling planner outage (`POST /planner/toggle`), reset `"available": true` afterward.

---

## 1. Input Parameters & Sample Payloads

### `POST /agent/runs` (`StartAgentRunRequest`)

| Field | Type | Required | Allowed Values / Bounds | Sample Value |
| :--- | :--- | :---: | :--- | :--- |
| `tenant_id` | `string` | **Yes** | `^[a-zA-Z0-9_-]+$` (`1–64`) | `"acme-fin"` |
| `goal` | `string` | **Yes** | `2–2000` chars | `"Check ticket INC-1042 and compute SLA credit."` |
| `max_steps` | `int \| null` | No (`6`) | `1..20` | `6` |
| `max_tool_calls` | `int \| null` | No (`5`) | `0..20` | `5` |
| `planned_steps` | `list \| null` | No (`null`) | Optional scripted actions | `null` |
| `simulate_tool_timeout` | `bool` | No (`false`) | Injects `TOOL_TIMEOUT` | `false` |
| `simulate_malformed_tool_output` | `bool` | No (`false`) | Injects `MALFORMED_TOOL_OUTPUT` | `false` |

### Environment Overrides

| Variable | Default | Purpose | Fault Test Example |
| :--- | :---: | :--- | :--- |
| `AGENT_PORT` | `8009` | Listening port | `99999` -> `AgentConfigError` |
| `AGENT_MAX_STEPS` | `6` | Iteration ceiling | `1` -> tests `STOPPED_LOOP_LIMIT` |
| `AGENT_MAX_DUPLICATE_CALLS` | `2` | Loop circuit breaker | `1` -> stops repeated calls fast |

---

## 2. Commands

```bash
./phases/09-agent-runtime-tools/scripts/smoke-test.sh
./phases/09-agent-runtime-tools/scripts/run-local.sh
./phases/09-agent-runtime-tools/scripts/validate.sh
uv run pytest tests/boundary -v
./scripts/devsecops-scan.sh --phase 09-agent-runtime-tools
```
