# Recovery Results — Phase 09

- **Interrupt & resume (`test_interrupt_resume_and_recovery.py`):** Interrupting after step 1 saved `steps_executed=1` (`lookup_ticket`) cleanly in `INTERRUPTED`; calling `POST /agent/runs/{id}/resume` completed `calculate_sla_credit` + `FINAL_ANSWER` (`tool_calls_executed == 2`, `COMPLETED`) without re-executing `lookup_ticket`.
- **Approval pause & reject/approve (`test_agent_loop_and_approval.py`, `test_approval_interrupt_isolation.py`):** Operator approval executes `scale_service_replicas` once and completes; operator rejection terminates cleanly in `REJECTED` (`0` tool calls); interrupting a paused run preserves `pending_action` intact with `0` mutations.
- **Inference fallback recovery (`B-08`):** Disabling `reasoning-pro` in Phase 08 automatically failed over to `balanced-std`, allowing Phase 09 to complete `lookup_ticket` seamlessly.
