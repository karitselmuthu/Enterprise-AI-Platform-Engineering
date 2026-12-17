# ADR-001: Bounded Local LRU/TTL Cache + ElastiCache Target over DynamoDB/SSM Misuse

## Status
Accepted

## Context
Phase 06 requires measurable latency reduction over repeated origin reads while enforcing TTL, LRU capacity bounds, explicit invalidation, and stampede protection. The Phase 06 scaffold lists `dynamodb, ssm, logs` for LocalStack because `elasticache` is unavailable in LocalStack Community.

## Decision
1. Do **not** emulate a cache using DynamoDB or SSM Parameter Store.
2. Implement an explicit, Redis-patterned `CacheService` (`OrderedDict` LRU + TTL + single-flight lock + fail-open fallback) locally in Python for fast, deterministic unit/integration/benchmark validation on an 8 GB Mac.
3. Map Terraform/AWS target caching to **Amazon ElastiCache Serverless**, while scoping LocalStack (`dynamodb, ssm, logs`) honestly to origin backing table, TTL parameter storage, and logs—and testing real ElastiCache only in an isolated AWS Sandbox.

## Consequences
- **Positive:** Clear separation between backing DB (`Phase 04`), async queue (`Phase 05`), and performance cache (`Phase 06`), with deterministic P95 speedup measurements and zero RAM waste.
- **Trade-off:** Multi-instance distributed cache coherence across multiple containers requires Redis/ElastiCache in AWS Sandbox rather than in-process memory.
