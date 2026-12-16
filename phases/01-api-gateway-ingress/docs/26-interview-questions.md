# 26 — Architecture Interview Questions & Answers

> **Phase:** `01-api-gateway-ingress`

1. **Why keep authentication, validation, and throttling decoupled from model routing?**  
   Clients rely on stable edge contracts, rate limits, and auth boundaries even as backend LLM providers, prompt templates, or RAG pipelines change in Phases 07–08.
2. **Why should authentication fail closed (`503`/`401`) while logging fails open?**  
   Failing open on authentication lets unauthorized traffic reach costly downstream AI compute (`NFR-003`), whereas failing open on a telemetry sink preserves availability during transient log collector glitches (`FI-012`).
3. **Why enforce rate limiting before full payload schema validation?**  
   Checking per-caller quota early prevents abusive burst traffic from consuming CPU on JSON parsing and Pydantic validation.
4. **How does the local HS256 JWT design map to AWS production?**  
   Local claims (`sub`, `tenant_id`, `role`, `scopes`, `iss`, `aud`, `exp`) map directly to Amazon Cognito JWT authorizers + API Gateway usage plans/throttling, with asymmetric JWKS verification replacing the local shared secret.
