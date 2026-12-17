# Lessons Learned — Phase 04 (State and Agent Memory Management)

1. **Separating State vs. Memory Contracts:** Keeping versioned optimistic-locked checkpoints (`StateService`) separate from redacted contextual session entries (`MemoryService`) simplified retention, privacy, and workflow recovery logic.
2. **Single-Table DynamoDB + SQLite WAL Parity:** Using an explicit `(tenant_id, key)` data model allowed deterministic disk durability locally without containerizing Postgres on an 8 GB Mac, while preserving Terraform & boto3 DynamoDB compatibility.
3. **Boundary B-03 (`03 + 04`) Verification Value:** Testing real process restart across `03-workflow-orchestration` and `04-state-agent-memory` verified that checkpoint restoration resumes strictly at `next_step_index` without repeating earlier side effects.
