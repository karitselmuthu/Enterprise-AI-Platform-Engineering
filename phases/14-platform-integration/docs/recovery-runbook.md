# Recovery Runbook — End-to-End Platform Integration

> **Question answered:** How do we restore normal operations after cross-layer faults or environment spin-up?

## 1. Recover Injected Application Faults (`POST /platform/faults/toggle`)

1. Inspect live degraded components:
   ```bash
   curl -sS http://127.0.0.1:8014/platform/status | jq '.status, .dr_status, .telemetry_metrics'
   ```
2. Clear fault toggles on the impacted phase(s):
   - **Restore Phase `08` models (`fault_mode="ok"`):**
     ```bash
     curl -sS -X POST http://127.0.0.1:8014/platform/faults/toggle \
       -H "Content-Type: application/json" \
       -d '{"target_phase":"08","fault_active":false}'
     ```
   - **Restore Phase `10` policy engine / Phase `11` telemetry exporter / Phase `13` FinOps:** resend `/platform/faults/toggle` with `"target_phase": "<10|11|13>"`, `"fault_active": false`.
   - **Restore Phase `12` primary region (`us-east-1`) from SHA-256 verified snapshot (`snap-0001`):**
     ```bash
     curl -sS -X POST http://127.0.0.1:8014/platform/faults/toggle \
       -H "Content-Type: application/json" \
       -d '{"target_phase":"12","fault_active":false}'
     ```
3. Confirm recovery via `POST /platform/execute` (`status == "COMPLETED"`, `dr_region == "us-east-1"`) and `GET /platform/status` (`status == "ready"`).

## 2. Clean Up LocalStack, Containers & Ephemeral State

```bash
./phases/14-platform-integration/scripts/destroy.sh
rm -rf /tmp/eaipe_gate_e_*
```
