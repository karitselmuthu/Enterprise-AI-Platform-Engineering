# 01 — Business Problem Statement: API Gateway and Ingress

> **Phase:** `01-api-gateway-ingress`  
> **Guiding Principle:** Manage authentication, request validation, throttling and API access independently of model routing.

## 1. Enterprise Business Problem

Enterprise teams (Finance, Engineering, Security Operations, and Platform Release) submit diverse operational and AI-assisted service requests through internal portals, automation scripts, and CLI tools. Without a dedicated API Gateway and Ingress boundary in front of the Enterprise Service Request Application (`reference-app`), downstream compute, workflow, knowledge retrieval, and LLM inference services are exposed directly to unauthenticated callers, malformed payloads, traffic bursts, and tight coupling between client APIs and backend model routing.

Exposing internal AI and service-request backends directly creates four immediate business risks:

1. **Uncontrolled Access & Security Exposure:** Each backend service must re-implement token verification and role checks, leading to inconsistent enforcement and potential unauthorized invocation of privileged operations or costly LLM endpoints.
2. **Cost & Capacity Exhaustion:** Without edge throttling and per-client rate limits, a runaway automation script or noisy neighbor can flood downstream compute and model-inference layers, driving unbounded latency and cloud/token spend.
3. **Brittle Client-to-Model Coupling:** Clients calling backend handlers directly break whenever model versions, routing rules, or internal workflow topologies evolve.
4. **Blind Operational Troubleshooting:** Without a centralized ingress layer minting correlation IDs and recording standardized request/error outcomes, cross-service debugging and SLA measurement fail during incidents.

## 2. Application Use Case

Phase 01 establishes a single, hardened HTTP ingress front door for the **Enterprise Service Request Application**. Every external or internal request (`knowledge-query`, `incident-triage`, `access-request`, `deployment-approval`) enters through the gateway, where it is:

- Assigned a traceable correlation ID,
- Authenticated (JWT/token identity verification) and authorized (role/scope check),
- Rate-limited against configured client/tenant thresholds,
- Validated against strict header and payload contracts (`platform_shared.ServiceRequest`),
- Routed cleanly to an isolated downstream mock backend (substituting for Phase 02+ services),
- Returned to the caller using standardized success or error envelopes without leaking internal stack traces or credentials.

## 3. Consumers and Stakeholders

| Group | Examples | Primary Expectations |
| :--- | :--- | :--- |
| **API Consumers (Internal Teams & Bots)** | Finance analysts (`acme-fin`), SRE on-call (`acme-eng`), SecOps (`acme-sec`), Release automation (`acme-plat`) | Predictable request/response contracts, clear HTTP error codes (`400`/`401`/`403`/`429`/`503`/`504`), fast rejection of invalid calls |
| **Platform Engineering & SRE** | Platform builders, on-call responders | 100% correlation ID propagation, structured JSON logs without secrets, deterministic throttling, safe failure modes |
| **Security & Governance** | CloudSec, IAM & Compliance | Zero unauthenticated/unauthorized traffic reaching downstream services, least-privilege boundaries, auditability |
| **FinOps & Product Owners** | Engineering leadership, FinOps analysts | Protection against traffic spikes, tenant-attributed usage metrics, predictable infrastructure cost |

## 4. Existing Challenges (Without Phase 01 Ingress)

Inspecting the baseline `reference-app` confirms that `handle_service_request` currently validates only `category` inside Python code and assumes:

- Callers are already authenticated and authorized,
- Payloads conform to `ServiceRequest` without HTTP header checks, size limits, or content-type enforcement,
- Traffic volume is benign (no rate limiting or burst protection),
- Downstream availability is guaranteed (no timeout, `503`/`504` gateway error mapping, or standardized `ErrorEnvelope` HTTP handling).

## 5. Expected Business Outcomes

By completing Phase 01 independently before Phases 02–13:

1. **Decoupled Edge Boundary:** Authentication, validation, throttling, and API access control are enforced cleanly at the edge without embedding model-routing or workflow logic.
2. **Protected Downstream Layers:** Zero unauthorized, malformed, or rate-excessive requests reach downstream compute or AI inference services.
3. **Uniform Client Experience:** Every consumer receives consistent JSON responses, correlation headers, and actionable error codes.
4. **Observable & Recoverable Baseline:** Every request outcome is logged and metered, and controlled failure/recovery drills prove predictable behavior under backend outages and traffic bursts.
