# Known Limitations — Phase 09

1. **Synthetic tool side effects locally:** Tools (`lookup_ticket`, `calculate_sla_credit`, `scale_service_replicas`) return deterministic synthetic dicts rather than mutating live AWS ECS or production incident queues.
2. **In-memory run store by default locally:** `AgentSessionStore` preserves checkpoints in memory unless wired to DynamoDB (`ddb_client` / LocalStack), so process restarts without external DynamoDB do not retain historical runs.
3. **Offline Semgrep rule fetch:** `semgrep` inside the offline terminal sandbox exits `2` (`WARN`); full `p/python` + `p/secrets` SAST executes in GitHub Actions CI.
