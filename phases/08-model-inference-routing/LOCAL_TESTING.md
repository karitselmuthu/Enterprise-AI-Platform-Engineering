# Local Testing Guide — Phase 08 (Model Inference & Intelligent Routing)

Standalone instructions and **input parameter reference** for testing Phase 08 on an **8 GB RAM Mac**.

> **Safe Swagger UI execution order (`http://127.0.0.1:8008/docs`):**
> 1. Run `GET /health`, `GET /ready`, and `GET /models`.
> 2. Send a `classification` request (`POST /inference/complete`) -> routes to `fast-lite`.
> 3. Send a `reasoning` request -> routes to `reasoning-pro` with normalized tokens + USD cost.
> 4. Test grounded RAG abstention (`rag_answered: false`) -> returns `abstained: true` (`0` tokens consumed).
> 5. Inject a fault (`POST /providers/toggle` `{"model_id": "reasoning-pro", "fault_mode": "throttled"}`), re-send a `reasoning` request -> observes `fallback_used: true` to `balanced-std`, then reset `"fault_mode": "ok"`.

---

## 1. Input Parameters & Sample Payloads

### `POST /inference/complete` (`InferenceRequest`)

| Field | Type | Required | Allowed Values / Bounds | Sample Value |
| :--- | :--- | :---: | :--- | :--- |
| `tenant_id` | `string` | **Yes** | `^[a-zA-Z0-9_-]+$` (`1–64`) | `"acme-fin"` |
| `task_class` | `enum` | No (`"rag-qa"`) | `classification`, `summarization`, `rag-qa`, `reasoning` | `"rag-qa"` |
| `prompt` | `string` | **Yes** | `2–8000` chars | `"Summarize SLA targets."` |
| `preferred_model` | `enum \| null` | No | `fast-lite`, `balanced-std`, `reasoning-pro` | `null` |
| `max_tokens` | `int \| null` | No (`512`) | `16..8192` | `512` |
| `allow_fallback` | `bool \| null` | No (`true`) | `true` / `false` | `true` |
| `context_chunks` | `list[string]` | No (`[]`) | Retrieved RAG passages | `["[sla-policy-2026@v1#0] ..."]` |
| `citations` | `list[object]` | No (`[]`) | Phase 07 citations | `[{"doc_id": "sla-policy-2026", ...}]` |
| `rag_answered` | `bool \| null` | No (`null`) | `false` triggers safe abstention | `true` |

### Environment Overrides

| Variable | Default | Purpose | Fault Test Example |
| :--- | :---: | :--- | :--- |
| `INF_PORT` | `8008` | Listening port | `99999` -> `InferenceConfigError` |
| `INF_PROVIDER_BACKEND` | `mock` | Inference backend (`mock` \| `bedrock`) | `vertex` -> `InferenceConfigError` |
| `INF_BEDROCK_MODEL_MAP` | `{}` | JSON alias map (`{"fast-lite":"apac.amazon.nova-micro-v1:0"}`) | Unresolved placeholder alias -> `422 UNRESOLVED_BEDROCK_MODEL_ID` |
| `INF_BEDROCK_FAST_LITE_ID` / `_BALANCED_STD_ID` / `_REASONING_PRO_ID` | `""` | Per-tier Bedrock model/profile ID overrides | `"fast-lite@2026-01"` -> rejected before `converse()` |
| `INF_TENANT_BUDGET_USD` | `0.25` | Cumulative USD cap per tenant | `0.0001` -> tests `402 BUDGET_EXHAUSTED` |
| `INF_ALLOW_FALLBACK` | `true` | Global fallback toggle | `false` -> surfaces primary `429`/`503`/`504` |

---

## 2. Commands

```bash
./phases/08-model-inference-routing/scripts/smoke-test.sh
./phases/08-model-inference-routing/scripts/run-local.sh
./phases/08-model-inference-routing/scripts/validate.sh
uv run pytest tests/boundary -v
./scripts/devsecops-scan.sh --phase 08-model-inference-routing
```

## 3. Bedrock Backend & Opt-In AWS Sandbox Testing

> **Data-residency warning:** Requests on `global.*` inference profiles (such as `global.anthropic.claude-sonnet-4-6`) may be processed outside India (`ap-south-1`). **Use only synthetic data** with them.

```bash
# Run the router against AWS Bedrock Runtime (requires AWS credentials & model access)
PLATFORM_ENV=aws INF_PROVIDER_BACKEND=bedrock \
  INF_BEDROCK_REASONING_PRO_ID="global.anthropic.claude-sonnet-4-6" \
  ./phases/08-model-inference-routing/scripts/run-local.sh

# Opt-in live AWS Bedrock contract test (skipped by default)
RUN_AWS_SANDBOX_TESTS=1 BEDROCK_MODEL_ID=us.amazon.nova-micro-v1:0 \
  PYTHONPATH=shared/src:reference-app/src:phases/08-model-inference-routing/src \
  uv run pytest phases/08-model-inference-routing/tests/integration/test_aws_bedrock_sandbox.py -v
```
