# Step 14 — Recovery Runbook (`12-reliability-disaster-recovery`)

1. Confirm healthy verified snapshot ID via `GET /dr/status`.
2. Execute `./phases/12-reliability-disaster-recovery/scripts/recovery/recover-primary.sh snap-0001` or `POST /dr/recover`.
3. Confirm `recovered: true`, `rto_met: true` (`<= 5.0s`), `rpo_met: true` (`<= 1.0s`), and `active_region == "us-east-1"`.
