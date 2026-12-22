# Recovery Runbook — AI SDLC Application Integration (`15-ai-sdlc-integration`)

> **Question answered:** How do we restore healthy Gate F promotion and clean up test artifacts?

## 1. Recovering Faulted SDLC Gates & Platform Dependencies

1. Check `/sdlc/status` for active blocks (`eval_regression_forced`, `dr_status.primary_healthy`, `status`):
   ```bash
   curl -sS http://127.0.0.1:8015/sdlc/status | jq
   ```
2. Reset injected faults via `POST /sdlc/faults/toggle` (`"fault_active": false`) for `"eval"`, `"08"`, `"10"`, `"11"`, `"12"`, or `"13"`:
   ```bash
   for target in eval 08 12; do
     curl -sS -X POST http://127.0.0.1:8015/sdlc/faults/toggle \
       -H "Content-Type: application/json" \
       -d "{\"target_phase\":\"${target}\",\"fault_active\":false}"
   done
   ```
3. Verify `/sdlc/status` returns `"status": "ready"` (`dr_status.active_region == "us-east-1"`) and run a verification release via `/sdlc/pipeline/execute` (`status == "COMPLETED"`, `release_status == "PROMOTED"`).

## 2. Clean Up Containers, LocalStack & Temporary Data

```bash
./phases/15-ai-sdlc-integration/scripts/destroy.sh
rm -rf /tmp/eaipe_gate_e_*
```
