# ADR-002: Typed Tool Registry, Approval Gate & Synthetic Execution Isolation

- **Status:** Accepted
- **Context:** Standalone Phase 09 tests must exercise multi-tool execution, argument errors, timeouts, malformed outputs, and approval pauses safely without live infrastructure mutations.
- **Decision:** Encapsulate synthetic tools (`lookup_ticket`, `calculate_sla_credit`, `scale_service_replicas`) behind a typed `ToolRegistry` declaring Pydantic input models, timeout bounds, and explicit `requires_approval` metadata, mirroring AWS Lambda tool workers in Terraform.
- **Trade-offs:** Real production tool side effects remain isolated to AWS Sandbox / Phase 14+ integration while all validation, retry, timeout, and human-approval contracts execute deterministically locally.
