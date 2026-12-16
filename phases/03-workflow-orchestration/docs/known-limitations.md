# Known Limitations — Phase 03 (Workflow Orchestration)

1. **In-Memory Checkpoint Store:** The local `ExecutionStore` persists checkpoints and history in process memory and resets on process restart (durable external state storage is addressed in Phase 04).
2. **Simulated Task Handlers:** `receive`, `validate`, `process`, `verify`, and `complete` run in-process for Phase 03 isolation rather than invoking Phase 02 containers over HTTP (deferred to Phase 14 integration).
3. **Offline Sandbox SAST Rule Fetch:** Running `semgrep --config auto` without internet access emits a warning locally; full `semgrep` Python & secrets rules execute in CI (`devsecops-matrix`).
