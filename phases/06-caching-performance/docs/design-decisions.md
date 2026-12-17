# Design Decisions — Phase 06 (Caching and Performance Optimization)

Phase 06 separates **cache behavior** from DynamoDB/SSM by choosing an **in-process LRU/TTL single-flight cache** locally and **Amazon ElastiCache** for AWS deployment (`ADR-001`), while using LocalStack's `dynamodb, ssm, logs` strictly as origin backing table, config parameters, and CloudWatch logging.

See [adr/ADR-001-cache-choice.md](adr/ADR-001-cache-choice.md) and [technology-selection.md](technology-selection.md).
