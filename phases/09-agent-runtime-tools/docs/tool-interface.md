# Tool Interface Specification — Phase 09

Every tool registered inside `ToolRegistry` provides:
- `name: str` & `description: str`
- `args_model: type[BaseModel]` (Pydantic `extra="forbid"` strict argument schema)
- `requires_approval: bool` (`false` for read/compute; `true` for state mutations)
- `handler(parsed_args, run_ctx) -> dict[str, Any]`
- Normalized failure handling: argument schema errors skip execution cleanly without crashing the agent loop, while execution timeouts / malformed responses trigger bounded tool retries or surface `FAILED` cleanly.
