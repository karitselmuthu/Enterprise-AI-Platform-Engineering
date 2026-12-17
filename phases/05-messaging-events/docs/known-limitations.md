# Known Limitations — Phase 05 (Messaging and Event Processing)

1. **In-Process Idempotency Ledger:** Local `IdempotencyLedger` stores applied keys in memory rather than external DynamoDB/Redis (cross-layer persistence is tested via Phase 04 in `B-05`).
2. **Standard (Non-FIFO) Ordering:** Ordering across concurrent messages is best-effort rather than strict per-partition FIFO; consumers rely on idempotency rather than sequence assumptions.
3. **Offline Sandbox SAST Rule Fetch:** `semgrep --config auto` warns locally offline and executes online in GitHub Actions CI.
