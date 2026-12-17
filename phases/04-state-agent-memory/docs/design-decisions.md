# Design Decisions — Phase 04 (State and Agent Memory Management)

Phase 04 selects **DynamoDB** as the primary cloud state and memory engine (`ADR-001`) and pairs it locally with a zero-dependency durable **SQLite WAL backend** (plus optional standby replica failover) and a `boto3` `DynamoDBAdapter` for LocalStack/AWS execution.

See [adr/ADR-001-state-storage.md](adr/ADR-001-state-storage.md) and [technology-selection.md](technology-selection.md).
