# Recovery Runbook — AI SDLC Platform Integration (`15-ai-sdlc-integration`)

> **Question answered:** How do we recover from failed promotions, storage/IAM outages, or platform faults?

## 1. Automated & Manual Version Rollback (`candidate` flow)

1. If `POST /sdlc/candidates/submit` (`auto_promote=true`) or `POST /sdlc/candidates/promote` encounters a simulated promotion failure, `PromotionManager` automatically transitions the run to `rolled_back` (`PROMOTION_FAILED_ROLLED_BACK`) and restores `active_version` to the prior known-good version.
2. To manually trigger rollback to the previous known-good release (or explicit `target_version`):
   ```bash
   curl -sS -X POST http://127.0.0.1:8015/sdlc/candidates/rollback \
     -H "Content-Type: application/json" \
     -d '{"reason":"Restore prior known-good candidate after health check alert"}' | jq
   ```
3. Confirm restored `active_version` and inspect candidate evidence via `GET /sdlc/candidates/{candidate_id}`.

## 2. Clearing Storage, CodeBuild, IAM, Eval & Platform Toggles

```bash
for target in eval s3 codebuild iam 08 10 11 12 13; do
  curl -sS -X POST http://127.0.0.1:8015/sdlc/faults/toggle \
    -H "Content-Type: application/json" \
    -d "{\"target_phase\":\"${target}\",\"fault_active\":false}"
done
curl -sS http://127.0.0.1:8015/sdlc/status | jq
```

## 3. Clean Up LocalStack & Temporary Artifacts

```bash
./phases/15-ai-sdlc-integration/scripts/destroy.sh
rm -rf /tmp/eaipe_gate_e_*
```
