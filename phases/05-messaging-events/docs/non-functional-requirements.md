# Non-Functional Requirements — Phase 05 (Messaging and Event Processing)

| ID | Category | Target | Measurement Method |
| :--- | :--- | :--- | :--- |
| NFR-001 | Throughput / Latency | P95 publish + consume cycle <= 50 ms locally | 50-message performance test |
| NFR-002 | Duplicate Side Effects | Zero (`0`) duplicate business outcomes per `idempotency_key` | Duplicate publish, crash-before-ack, B-04, B-05 tests |
| NFR-003 | Bounded Retries | Default `max_receive_count = 3` before DLQ quarantine | Failure-injection DLQ test |
| NFR-004 | Queue Capacity Cap | Bounded `max_queue_depth` (`500` locally) rejects excess (`503`) | Edge-case queue saturation test |
| NFR-005 | Privacy | Sensitive payload keys masked in consumer logs | Security redaction test |
| NFR-006 | Memory Cap | Container bounded at `256m` RAM / `0.5` CPU on 8 GB Mac | `docker-compose.yaml` |
