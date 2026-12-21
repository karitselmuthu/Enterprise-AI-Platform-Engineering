# Technology Selection & Step Functions Clarification (Step 06) — Phase 09

The Phase 09 scaffold README lists `lambda, stepfunctions, dynamodb, logs` for LocalStack. Step 06 clarifies why **Step Functions is NOT required in standalone Phase 09**:

| Capability | Standalone Phase 09 Choice | Why (Boundary from Phase 03) |
| :--- | :--- | :--- |
| **Agent Loop** | Python/FastAPI `AgentRuntime` (`port 8009`) | Dynamic `plan -> tool -> observe` loops run fine-grained steps; Phase 03 already owns ASL DAG orchestration (`stepfunctions`). |
| **Tool Sandboxing** | `ToolRegistry` + isolated `lambda` target | Individual tools map cleanly to standalone stateless AWS Lambda invocations without coupling to Step Functions. |
| **Session & Pause Ledger** | In-memory + `dynamodb` adapter | Stores run checkpoints & `AWAITING_APPROVAL` state for resume/restart tests (`dynamodb` supported natively in LocalStack `3.8`). |
| **Telemetry** | Structured JSON logs (`logs`) | Records step traces cleanly (`logs` supported natively in LocalStack `3.8`). |

### LocalStack Scope
LocalStack compose (`infrastructure/localstack/compose.yaml`) enables **`dynamodb,logs,lambda,iam`**, explicitly leaving `stepfunctions` to Phase 03 and end-to-end Phase 14 integration (`Gate C` / `Gate E`).
