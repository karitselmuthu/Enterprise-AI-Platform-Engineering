# Failover Strategy — Phase 10 (`10-security-governance`)

- **Security Default-Deny / Fail-Closed Posture:** Unlike read caches or observability buffers that can fail open, security enforcement must never fail open. When `policy_outage` or `secrets_outage` occurs (or when LocalStack `boto3` calls raise `ClientError` / `BotoCoreError`), Phase 10 raises HTTP `503` so unverified tool calls and secret reads cannot execute.
- **No Unaudited Bypass Path:** Audit entries continue capturing policy denial reasons without storing secret plaintext or raw unsafe prompts.
