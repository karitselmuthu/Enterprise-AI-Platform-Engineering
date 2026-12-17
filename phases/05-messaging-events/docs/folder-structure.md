# Folder Structure — Phase 05 (Messaging and Event Processing)

| Path | Responsibility |
| :--- | :--- |
| `config/messaging-targets.yaml` | Default port `8005`, queue/DLQ names, `max_receive_count`, visibility timeout, latency targets |
| `src/config/settings.py` | Fail-fast YAML & `MSG_*` env config (`MessagingSettings` / `PhaseSettings`) |
| `src/application/models.py` | Pydantic envelopes & Swagger examples (`PublishMessageRequest`, `ConsumeRequest`, `ReplayDlqRequest`) |
| `src/handlers/queue_broker.py` | SQS broker (visibility leases, receive counts, redrive DLQ) + `SQSAdapter` (`boto3`) |
| `src/handlers/idempotency.py` | `IdempotencyLedger` ensuring at-most-once business side effects + redaction helper |
| `src/application/publisher.py` | Enqueue service supporting duplicate delivery & delay simulation |
| `src/application/consumer.py` | Worker loop handling ACK, retries, poison quarantine, standby failover, and DLQ replay |
| `src/application/router.py` & `main.py` | FastAPI control plane on port `8005` |
| `infrastructure/terraform/` & `localstack/` | Hardened SQS + DLQ + `365d` CloudWatch Logs + scoped IAM |
| `fixtures/` & `tests/` | Valid, malformed, duplicate, poison fixtures + 9 test suites + B-04 & B-05 boundaries |
