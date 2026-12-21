# Cost Analysis — Phase 10 (`10-security-governance`)

| Component | Local Cost | Est. AWS Sandbox Monthly Baseline | Notes |
|---|---|---|---|
| FastAPI Policy & Guardrails Service | \$0.00 (local process / 256 MB container) | ~\$7–\$12 (ECS/Fargate micro or Lambda) | Sub-5 ms deterministic checks; negligible CPU |
| AWS KMS CMK (`alias/eaipe-phase10-cmk`) | \$0.00 (LocalStack / memory) | \$1.00 / key + \$0.03 per 10k API calls | Destroyed via `./scripts/destroy.sh` after sandbox check |
| AWS Secrets Manager (`/eaipe/phase10/*`) | \$0.00 (LocalStack / memory) | \$0.40 / secret + \$0.05 per 10k API calls | Single governed secret path in Phase 10 TF |
| CloudWatch Logs (`365d` KMS-encrypted) | \$0.00 (LocalStack / in-memory ring) | < \$1.00 at sandbox volume | Zero secret plaintext logged |
