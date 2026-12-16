# ADR-001: Use FastAPI as the Local API Gateway Framework

- **Status:** Accepted
- **Date:** 2026-12-16
- **Phase:** `01-api-gateway-ingress`

## Context
Phase 01 needs a lightweight local HTTP server that enforces strict contracts, middleware ordering, centralized error envelopes, and clean portability to AWS Lambda Proxy integration.

## Decision
Use **FastAPI** with **Pydantic v2** and **Uvicorn** for local and containerized execution, paired with an adapter (`lambda_handler.py`) for AWS Lambda/API Gateway events.

## Consequences
- Positive: Native OpenAPI/JSON Schema alignment, fast `httpx` / `TestClient` testing, low memory footprint (`< 100 MB` RSS).
- Negative: Local middleware ordering differs slightly from AWS API Gateway's managed stages, so `lambda_handler.py` invokes the same core router directly.
