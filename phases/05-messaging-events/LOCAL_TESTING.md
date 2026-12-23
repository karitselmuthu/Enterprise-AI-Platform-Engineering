# Local Testing Guide — Phase 05 (Messaging and Event Processing)

Standalone instructions and **input parameter reference** for testing Phase 05 on an **8 GB RAM Mac**.

> **Important Swagger UI order:**
> 1. Run `GET /health` and `GET /ready`.
> 2. Publish an event with `POST /messages/publish` (`duplicate_count: 2` demonstrates idempotency).
> 3. Run `POST /messages/consume` to process the queue, then check `GET /metrics` (`business_outcomes_applied == 1`, `duplicates_prevented == 1`).
> 4. To test DLQ quarantine and safe replay: publish with `simulate_poison: true`, call `POST /messages/consume`, inspect `GET /dlq`, then call `POST /dlq/replay`.

---

## 1. Input Parameters & Sample Test Values

### `POST /messages/publish` (`PublishMessageRequest`)

| Field | Type | Required | Allowed Values / Bounds | Sample Value |
| :--- | :--- | :---: | :--- | :--- |
| `tenant_id` | `string` | **Yes** | `^[a-zA-Z0-9_-]+$` (`1–64` chars) | `"acme-fin"` |
| `event_type` | `enum` | **Yes** | `service.requested`, `workflow.task.dispatched`, `state.checkpoint.saved`, `notification.dispatch` | `"workflow.task.dispatched"` |
| `idempotency_key` | `string` | **Yes** | `1–64` chars (consumer deduplicates per tenant + key) | `"msg-local-001"` |
| `payload` | `object` | No (`{}`) | Any JSON object (sensitive keys masked in logs) | `{"order_id": "ORD-100"}` |
| `correlation_id` | `string \| null` | No (`null`) | Max `64` chars | `"corr-local-001"` |
| `duplicate_count` | `int` | No (`1`) | `1 – 10` (simulates duplicate deliveries) | `1` (set `2` for dedup test) |
| `delay_seconds` | `float` | No (`0.0`) | `0.0 – 30.0` (deferred queue visibility) | `0.0` |
| `simulate_transient_failures` | `int` | No (`0`) | `0 – 10` (`>= 3` exhausts retries -> DLQ) | `0` |
| `simulate_poison` | `bool` | No (`false`) | `true` quarantines immediately to DLQ | `false` |
| `simulate_crash_before_ack` | `bool` | No (`false`) | `true` skips `DeleteMessage` ACK after side effect | `false` |

### Environment Variable Overrides (`.env` / shell)

| Variable | Default | Purpose | Fault Test Example |
| :--- | :---: | :--- | :--- |
| `MSG_PORT` | `8005` | Uvicorn listening port | `99999` -> `MessagingConfigError` |
| `MSG_BACKEND` | `memory` | Broker backend (`memory` \| `sqs`) | `rabbitmq` -> `MessagingConfigError` |
| `MSG_QUEUE_URL` | `""` | Primary SQS queue URL when `MSG_BACKEND=sqs` | Unset -> `503 BROKER_UNAVAILABLE` |
| `MSG_DLQ_URL` | `""` | SQS dead-letter queue URL for `nack`/`replay_dlq`/`list_dlq` | Unset -> DLQ replay disabled |
| `MSG_MAX_RECEIVE_COUNT` | `3` | Retry limit before DLQ redrive | `1` -> moves immediately to DLQ on fail |
| `MSG_VISIBILITY_TIMEOUT_SECONDS` | `35.0` | In-flight lease window (kept longer than 30s idempotency lease) | `0.05` -> fast visibility expiry |
| `MSG_MAX_QUEUE_DEPTH` | `500` | Queue saturation guard | `2` -> `503 QUEUE_CAPACITY_EXCEEDED` |
| `MSG_FAILOVER_ENABLED` | `true` | Standby consumer fallback switch | `false` -> primary worker down fails |
| `MSG_IDEMPOTENCY_BACKEND` | `auto` (`dynamodb` when `MSG_BACKEND=sqs`, else `sqlite`) | Durable store (`auto` \| `sqlite` \| `dynamodb`) | `redis` -> `MessagingConfigError` |
| `MSG_IDEMPOTENCY_DB_PATH` | `""` (shared `/tmp/eaipe-phase05/...`) | SQLite WAL file path shared across restarts/replicas | Point 2 workers to same file |
| `MSG_IDEMPOTENCY_TABLE_NAME` | `eaipe-phase05-idempotency` | DynamoDB conditional-claim table (`dynamodb`) | `""` -> `MessagingConfigError` |
| `MSG_IDEMPOTENCY_LEASE_SECONDS` | `30.0` | In-progress lease expiry window before reclaim | `0.0` -> `MessagingConfigError` |
| `MSG_IDEMPOTENCY_RETENTION_SECONDS` | `86400` | Post-completion retention TTL (omitted while `IN_PROGRESS`) | `0` -> `MessagingConfigError` |

> **Delivery vs. Side-Effect Guarantee:** Amazon SQS Standard provides **at-least-once** delivery (duplicates and out-of-order redeliveries can occur). When backed by a shared persistent `SQLiteIdempotencyStore` (local/single-host) or `DynamoDBIdempotencyStore` (`MSG_IDEMPOTENCY_BACKEND=dynamodb` with conditional writes), `IdempotencyLedger` provides **at-most-once / effectively-once side-effect execution** across restarts and concurrent replicas.

---

## 2. Local Python & Swagger UI Testing

```bash
./phases/05-messaging-events/scripts/smoke-test.sh
./phases/05-messaging-events/scripts/run-local.sh
```

Open **`http://127.0.0.1:8005/docs`** or test duplicate suppression via `curl`:

```bash
curl -s -X POST http://127.0.0.1:8005/messages/publish \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"acme-fin","event_type":"workflow.task.dispatched","idempotency_key":"dup-demo-1","payload":{"task":"notify"},"duplicate_count":3}' | python3 -m json.tool

curl -s -X POST http://127.0.0.1:8005/messages/consume \
  -H "Content-Type: application/json" -d '{"max_messages":10}' | python3 -m json.tool
```

## 3. Automated Validation, Boundary B-04/B-05 & DevSecOps Scans

```bash
./phases/05-messaging-events/scripts/validate.sh
uv run pytest tests/boundary -v
./scripts/devsecops-scan.sh --phase 05-messaging-events
```

## 4. Docker / Colima & Scoped LocalStack (`sqs,logs`)

```bash
make colima-start
./phases/05-messaging-events/scripts/run-docker.sh
curl -s http://localhost:8005/ready | python3 -m json.tool
make container-scan PHASE=05-messaging-events
PLATFORM_ENV=docker ./phases/05-messaging-events/scripts/destroy.sh

PLATFORM_ENV=localstack ./phases/05-messaging-events/scripts/deploy.sh
terraform -chdir=phases/05-messaging-events/infrastructure/terraform init
terraform -chdir=phases/05-messaging-events/infrastructure/terraform plan
PLATFORM_ENV=localstack ./phases/05-messaging-events/scripts/destroy.sh
make colima-stop
```

## 5. SQS Backend & Opt-In AWS Sandbox Testing

```bash
# Run the service against LocalStack or AWS SQS
MSG_BACKEND=sqs \
  MSG_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789012/eaipe-phase05-events \
  MSG_DLQ_URL=https://sqs.us-east-1.amazonaws.com/123456789012/eaipe-phase05-events-dlq \
  ./phases/05-messaging-events/scripts/run-local.sh

# Opt-in live AWS Sandbox contract test (skipped by default)
RUN_AWS_SANDBOX_TESTS=1 MSG_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789012/eaipe-phase05-events \
  PYTHONPATH=shared/src:reference-app/src:phases/05-messaging-events/src \
  uv run pytest phases/05-messaging-events/tests/integration/test_aws_sqs_sandbox.py -v
```
