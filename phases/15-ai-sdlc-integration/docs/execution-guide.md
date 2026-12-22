# Step 10 — Execution Guide (`15-ai-sdlc-integration` — Gate F)

## 1. Local In-Process Gate F Execution (8 GB Mac Safe)

```bash
# 1. Single-command closed-loop smoke test (6 stages + ordering.py + 13 mounted layers)
./phases/15-ai-sdlc-integration/scripts/smoke-test.sh

# 2. Interactive FastAPI server & Swagger UI (http://127.0.0.1:8015/docs)
./phases/15-ai-sdlc-integration/scripts/run-local.sh
```

Verify readiness & run a closed-loop pipeline + SRE feedback check:

```bash
curl -sS http://127.0.0.1:8015/health
curl -sS http://127.0.0.1:8015/ready

curl -sS -X POST http://127.0.0.1:8015/sdlc/pipeline/execute \
  -H "Content-Type: application/json" \
  -d @phases/15-ai-sdlc-integration/fixtures/valid/execute-pipeline.json

curl -sS -X POST http://127.0.0.1:8015/sdlc/sre/incident-review \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"acme-fin","incident_id":"INC-2048","summary":"Latency spike","impacted_phase":"08-model-inference-routing","follow_up_title":"Add circuit breaker alert"}'
```

## 2. Optional LocalStack (`codebuild,s3,iam,logs`) & Terraform

```bash
make colima-start
./phases/15-ai-sdlc-integration/scripts/setup.sh
./phases/15-ai-sdlc-integration/scripts/deploy.sh
./phases/15-ai-sdlc-integration/scripts/destroy.sh
make colima-stop
```
