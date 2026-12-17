# ADR-001: Provider-Neutral Inference Adapter & Mock Provider Strategy

- **Status:** Accepted
- **Context:** Phase 08 README lists `bedrock,ssm,logs` for LocalStack, yet LocalStack OSS does not emulate `bedrock-runtime` and automated CI runs without live AWS Bedrock credentials.
- **Decision:** Define a strict `ModelProvider` contract (`src/providers/base.py`), build a deterministic fault-injectable `MockModelProvider` (`src/providers/mock_provider.py`) representing three pinned model tiers, and isolate `boto3.client("bedrock-runtime")` inside `BedrockProviderAdapter` (`src/providers/bedrock_adapter.py`).
- **Trade-offs:** Local runs validate routing, error handling, budget accounting, and citation preservation deterministically without live foundation-model quality variation; real token generation is exercised only in controlled AWS Sandbox tests.
