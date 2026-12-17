# ADR-001: SQS Standard + DLQ + Consumer Idempotency without Adding Every Service by Default

## Status
Accepted

## Context
The Phase 05 LocalStack scaffold lists `sqs, sns, events, logs`. Adding all three services upfront (`EventBridge -> SNS -> SQS -> DLQ`) increases Terraform surface area, LocalStack memory usage on an 8 GB Mac, and operational debugging complexity even though our practice workload has one producer and one asynchronous worker group.

## Decision
Implement **SQS Standard + Redrive Dead-Letter Queue (DLQ) + CloudWatch Logs** as the primary infrastructure pattern, paired locally with an in-process `InMemorySQSBroker` (modeling visibility deadlines, `receive_count`, delay, and DLQ redrive) plus a `boto3` `SQSAdapter` and a consumer `IdempotencyLedger`. Defer SNS fan-out and EventBridge rules until a downstream phase introduces multiple independent subscribers.

## Consequences
- **Positive:** Minimal 8 GB Mac RAM footprint, zero idle rules/topics, explicit at-least-once visibility semantics, and clear enforcement of consumer-side business idempotency.
- **Trade-off:** Standard queue ordering is best-effort rather than strict FIFO (idempotency handles out-of-order redeliveries safely).
