# 03 — Scope and Exclusions

> **Phase:** `01-api-gateway-ingress`  
> **Guiding Principle:** Manage authentication, request validation, throttling and API access independently of model routing.

## 1. In-Scope Capabilities (Phase 01)

Phase 01 owns **only** the API ingress and gateway control boundary:

1. **HTTP Ingress Endpoints:**
   - `GET /health` and `GET /ready` operational probes
   - `POST /api/v1/requests/validate` dry-run request validation
   - `POST /api/v1/requests` authenticated request ingress and mock-backend dispatch
   - `GET /metrics` role-protected operational metrics endpoint
2. **Edge Security Controls:**
   - Local JWT authentication (signature, expiry, issuer/audience validation) aligned with AWS Cognito / JWT authorizer patterns
   - Role and scope-based authorization (`Authorization`)
   - Sensitive-field redaction so credentials and secrets never appear in logs
3. **Traffic Protection & Contract Enforcement:**
   - Configurable rate limiting / throttling (HTTP `429` and automatic window reset recovery)
   - Header validation (`Content-Type`, payload size limits, correlation ID handling)
   - Schema validation via Pydantic and JSON Schema / OpenAPI contracts
4. **Resilience & Observability at Ingress:**
   - Correlation ID generation and propagation across logs and response headers
   - Controlled handling of downstream mock-backend failures and timeouts (`503` / `504`)
   - Structured JSON logging and basic request/latency/error counters
5. **Local-First Infrastructure & Verification:**
   - Local Python execution (`FastAPI` + `uvicorn`), Docker/Colima containerization, Terraform + LocalStack API Gateway/Lambda alignment, and full negative/edge/failure-injection/recovery/security/performance test suites.

## 2. Out-of-Scope / Excluded Capabilities (Deferred to Later Phases)

To preserve strict layer independence, the following capabilities are **explicitly excluded** from Phase 01:

| Excluded Capability | Owning Phase | Reason for Exclusion |
| :--- | :--- | :--- |
| Autoscaling compute fleets and container orchestration | Phase 02 (`02-compute-runtime`) | Phase 01 uses a single local FastAPI/Lambda handler + mock backend |
| Multi-step workflows, retries, checkpoints, pause/resume | Phase 03 (`03-workflow-orchestration`) | Gateway must stay thin and synchronous/non-orchestrating |
| Persistent session state, database storage, agent memory | Phase 04 (`04-state-agent-memory`) | Gateway is stateless aside from in-memory rate-limit counters |
| Asynchronous queues, event buses, idempotency stores | Phase 05 (`05-messaging-events`) | Async queuing and deduplication belong to Phase 05 |
| Response caching and semantic caching | Phase 06 (`06-caching-performance`) | Gateway measures ingress latency without caching responses |
| Document ingestion, chunking, embeddings, RAG retrieval | Phase 07 (`07-data-ingestion-rag`) | No vector stores or knowledge grounding in Phase 01 |
| LLM selection, prompt routing, token fallback, model versioning | Phase 08 (`08-model-inference-routing`) | Ingress must remain completely independent of model routing |
| Autonomous agent loops, tool calling, human-in-the-loop | Phase 09 (`09-agent-runtime-tools`) | No agent execution in Phase 01 |
| Deep content safety / PII ML guardrails | Phase 10 (`10-security-governance`) | Phase 01 covers edge authn/authz, input bounds, and log redaction only |
| Distributed tracing dashboards, LLM evals, prompt versioning | Phase 11 (`11-observability-agentops`) | Phase 01 emits local structured logs and basic counters only |
| Multi-region failover and cross-layer chaos drills | Phase 12 & Phase 16 | Phase 01 validates local backend failure/failover simulation only |
| Token cost attribution and automated budget enforcement | Phase 13 (`13-finops`) | Phase 01 documents estimated resource/AWS costs only |

## 3. Boundary Verification Rule

If a proposed feature requires calling an LLM, querying a vector store, persisting business state in a database, or orchestrating multi-step retries, **it does not belong in Phase 01** and must remain behind the mock backend interface.
