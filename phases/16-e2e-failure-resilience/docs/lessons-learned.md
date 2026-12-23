# Lessons Learned — End-to-End Failure and Resilience Validation

> **Question answered:** What did practical implementation teach us?

1. **CloudWatch `treat_missing_data = "notBreaching"` Resets `set_alarm_state` After 60s:** Flipping a `CLOUDWATCH_METRIC` alarm once with `set_alarm_state(StateValue="ALARM")` auto-resets to `OK` on the next 60s evaluator cycle if no unhealthy metric points exist. Publishing real `PrimaryEndpointUnhealthy = 1.0` datapoints via `put_metric_data` every 15s sustained `ALARM` cleanly and triggered Route 53 Private Hosted Zone failover (`10.16.1.115 -> 10.17.1.251`) in **`83.72s`**.
2. **Route 53 Dual-Unhealthy Deterministic Fallback:** When both `PRIMARY` (`ap-south-1`) and `SECONDARY` (`ap-southeast-1`) health checks enter `ALARM` (`6` observations each), Route 53 returns the `PRIMARY` record (`10.16.1.115`) rather than returning `NXDOMAIN`, avoiding silent DNS blackout.
3. **AWS FIS Target, Service & Propagation Reality:**
   - `aws:iam:role` rejects `resource_tag` selectors (`ValidationException`) and `aws:fis:inject-api-unavailable-error` rejects `s3`/`dynamodb`/`kms`; native `aws:network:disrupt-vpc-endpoint` and `aws:network:disrupt-connectivity` (`scope="s3"`) cleanly disrupt sandbox-tagged targets.
   - EC2 data-plane fault propagation requires `~20–25s` after `status == "running"` before probes observe TCP `443` / S3 blackholes (`4s` was too early). Stopped experiments cannot be resumed and require launching a fresh experiment ID.
4. **AWS Lambda Concurrency Quota Floor & Support Process (`PRR-02`):** Accounts with a new-account cap of `10` cannot request `desired-value = 50` via `aws service-quotas request-service-quota-increase` because AWS checks against the regional `1000.0` default (`IllegalArgumentException`), requiring an AWS Support quota case before enabling `reserved_concurrent_executions >= 2`.
5. **Bedrock Inference Profile IDs & Credential Injection (`Phase 08`):** `ap-south-1` rejects bare `anthropic.claude-haiku-4-5-20251001-v1:0` on-demand invocation without an inference profile, whereas `apac.amazon.nova-micro-v1:0` passes live `converse` calls cleanly in `0.55s`. Scripts using `aws login` require `botocore[crt]`.
6. **Deterministic Triage Enforcement Remains Mandatory for Ollama (`llama3.2-sdlc:8k`):** Live Ollama (`llama3.2-sdlc:8k`) dropped required issues (`SHOP-1`, `OPS-4`), violated cycles, and misclassified `'Not ready'` issues (`provider_ready=false`), while `claude` also violated a cycle rule (`OPS-2`) on `triage-prioritize-vague`.

