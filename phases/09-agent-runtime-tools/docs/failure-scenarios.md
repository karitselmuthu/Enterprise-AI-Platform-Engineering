# Failure Scenarios — Phase 09

| Failure Case | Error Code | Retried? | Final Status / HTTP |
| :--- | :--- | :---: | :--- |
| Unregistered tool name | `UNKNOWN_TOOL` | No | Run `FAILED` |
| Invalid tool argument schema | `INVALID_TOOL_ARGS` | No | Run `FAILED` |
| Tool execution exceeds `tool_timeout_seconds` | `TOOL_TIMEOUT` | Yes (`max_tool_retries=1`) | Run `FAILED` |
| Tool returns empty/malformed output | `MALFORMED_TOOL_OUTPUT` | Yes (`max_tool_retries=1`) | Run `FAILED` |
| Planner / inference dependency down | `MODEL_UNAVAILABLE` | Fails fast | HTTP `503` (`/ready` `503`) |
