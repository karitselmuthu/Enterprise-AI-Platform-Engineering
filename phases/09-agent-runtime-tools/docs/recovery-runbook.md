# Recovery Runbook — Phase 09

## 1. Resuming an Interrupted Agent Run
1. Inspect run checkpoint via `GET /agent/runs/{run_id}` (verify `status: "INTERRUPTED"` and completed `trace` entries).
2. Resume from the saved step index without re-running prior tool calls:
   ```bash
   curl -s -X POST http://127.0.0.1:8009/agent/runs/<run_id>/resume -H "Content-Type: application/json" -d '{"clear_faults":true}'
   ```

## 2. Resolving Consequential Approval Pauses
Call `POST /agent/runs/{run_id}/approve` with `{"approved": true, "reviewer_id": "<id>"}` to execute the queued action and continue to completion, or `"approved": false` to terminate safely as `REJECTED`.

## 3. Restoring Planner / Model Dependency Availability
Reset planner availability via `POST /planner/toggle` (`{"available": true}`) and verify `GET /ready` returns `200 ready`.
