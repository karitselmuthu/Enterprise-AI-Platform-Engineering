# Recovery Runbook — Phase 04 (State and Agent Memory Management)

1. **Restore After Process Restart:** Restart `./phases/04-state-agent-memory/scripts/run-local.sh` pointed at the same `STATE_DB_PATH` SQLite WAL file; paused workflow checkpoints and memory remain intact (`GET /state/{tenant_id}/{state_key}`).
2. **Resolve Concurrent Version Conflicts (`409`):** Re-read `GET /state/{tenant_id}/{state_key}` to obtain the latest `version`, merge state deltas, and retry `PUT` with updated `expected_version`.
3. **Clear Expired Bloat:** Trigger `POST /retention/sweep` to purge expired state and memory rows cleanly.
4. **Recover Storage Outage:** Restore primary backend availability or failover replica and verify `GET /ready` returns `200`.
