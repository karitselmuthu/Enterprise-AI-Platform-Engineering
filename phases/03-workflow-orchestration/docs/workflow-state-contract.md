# Workflow State Contract — Phase 03

## Ordered Steps
`["receive", "validate", "process", "verify", "complete"]`

## Execution Status Enum
| Status | Terminal? | Description |
| :--- | :---: | :--- |
| `PENDING` | No | Registered before first step executes |
| `RUNNING` | No | Actively progressing through steps |
| `PAUSED` | No | Halted cleanly after `pause_after_step`; resumable via `/resume` |
| `INTERRUPTED` | No | Stopped mid-execution at last checkpoint; resumable via `/resume` |
| `SUCCEEDED` | Yes | All 5 steps completed and verified |
| `FAILED` | Yes | Permanent error, malformed output, or exhausted transient retries |
| `TIMED_OUT` | Yes | Step execution exceeded `step_timeout_seconds` |
| `CANCELLED` | Yes | Explicitly cancelled while paused or interrupted |

## Checkpoint Invariants
- `completed_steps`: Ordered list of finished step names (never contains duplicates).
- `next_step_index`: Always equals `len(completed_steps)` while resumable; resuming starts strictly at `WORKFLOW_STEPS[next_step_index]`.
- `step_outputs`: Map of `step_name -> output dict` merged into subsequent steps.
