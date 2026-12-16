# Core Concepts — Phase 03 (Workflow Orchestration)

1. **State Machine (ASL):** A declarative graph of named states (`Task`, `Wait`, `Choice`, `Fail`, `Succeed`) where transitions, `Retry`, and `Catch` policies live outside individual business functions.
2. **Transient vs. Permanent Faults:** Network blips or temporary downstream unavailability are *retryable* up to a fixed attempt cap (`max_retries`); invalid business rules (`PermanentTaskError`) or schema violations (`MalformedOutputError`) are *terminal* and routed immediately to `FAILED`.
3. **Timeout Budget:** Each step runs inside a bounded `step_timeout_seconds` budget so stalled tasks transition deterministically to `TIMED_OUT`.
4. **Checkpoint & Pause/Resume:** Persisting `current_step_index`, `completed_steps`, and step outputs lets an execution pause cleanly (`PAUSED`) or survive interruption (`INTERRUPTED`), then resume strictly at the next uncompleted step without re-running or silently skipping prior steps.
5. **Idempotency:** Associating an `idempotency_key` with an execution guarantees duplicate trigger calls return the original execution record instead of launching redundant work.
