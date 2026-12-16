# Learning Objectives — Phase 03 (Workflow Orchestration)

| ID | Concept | Practical Application in Phase 03 |
| :--- | :--- | :--- |
| LO-01 | Explicit state machines & transitions | Five-step ASL state machine (`service-request.asl.json`) and local state transition history |
| LO-02 | Bounded retries vs. non-retryable errors | Retrying `TransientTaskError` up to `max_retries` with backoff while fast-failing `PermanentTaskError` |
| LO-03 | Step timeouts & error routing | Routing execution exceeding `step_timeout_seconds` to `TIMED_OUT` without infinite hangs |
| LO-04 | Checkpointing & execution history | Persisting per-step checkpoint index and JSON history events for auditability |
| LO-05 | Pause, interrupt, and safe resume | Pausing after a target step or recovering an interrupted workflow from its last completed checkpoint |
| LO-06 | Idempotent workflow submission | Returning existing execution when the same `idempotency_key` is submitted twice |
| LO-07 | Managed cloud orchestration mapping | Translating local engine & task handlers cleanly to AWS Step Functions, Lambda, and CloudWatch Logs |
