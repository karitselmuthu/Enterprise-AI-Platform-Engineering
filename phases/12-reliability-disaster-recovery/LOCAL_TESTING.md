# Local Testing Guide — Phase 12 (`12-reliability-disaster-recovery`)

## 1. Safe Execution Order

1. `GET /health` & `GET /ready`
2. `POST /dr/snapshots` -> create baseline state checkpoint (`snap-0001`).
3. `POST /dr/probe` (`region="primary", healthy=false` x2) -> observe failover to `us-west-2`.
4. `GET /dr/status` -> confirm `failover_active: true`.
5. `POST /dr/recover` (`snapshot_id="snap-0001"`) -> verify SHA-256, failback to `us-east-1`, and inspect `rto_ms` & `rpo_seconds`.
6. *(Fault Injection)* `POST /dr/snapshots/corrupt` then `POST /dr/recover` -> confirms HTTP `422 CHECKSUM_MISMATCH` blocks corrupt restores.

## 2. Environment Overrides (`DR_*`)

- `DR_PORT` (`8012`), `DR_FAILOVER_THRESHOLD` (`2`), `DR_RTO_SECONDS` (`5.0`), `DR_RPO_SECONDS` (`1.0`).
