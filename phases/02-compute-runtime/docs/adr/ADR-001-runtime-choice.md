# ADR-001: Select Containerized Runtime (ECS Fargate Alignment) as Primary Phase 02 Target

- **Status:** Accepted
- **Date:** 2026-12-16
- **Phase:** `02-compute-runtime`

## Context
Phase 02 must demonstrate process and container lifecycle management, health vs. readiness probes, bounded CPU/memory resource limits, `SIGTERM` graceful shutdown with in-flight draining, and task replacement.

## Decision
Target a **containerized Python runtime (`FastAPI` + `uvicorn` in Docker/Colima, aligned with Amazon ECS on Fargate)** as the primary implementation, and evaluate AWS Lambda only as an alternative comparison in `docs/technology-selection.md`. Scope LocalStack to `ecs,ecr,logs`.

## Consequences
- Positive: Directly exercises `Dockerfile` packaging, Docker `HEALTHCHECK`, `mem_limit: 256m`, `SIGTERM` signal handling, and ECS Fargate task definitions in Terraform.
- Negative: Local ECS/Fargate LocalStack emulation varies between Community and Pro tiers, so container lifecycle and graceful shutdown are verified directly via Python subprocesses and Docker/Colima, while Terraform defines the AWS ECS/ECR/CloudWatch resources.
