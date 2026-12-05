---
paths:
  - "integrations/mcp/**"
  - "scripts/mcp_token.py"
---

# MCP server conventions

- The server is optional and read-only. The app, the graph and the worker never import `integrations.mcp`
  (a test checks this); it is started on its own with `make mcp` over stdio.
- It exposes exactly the five tools in `READ_TOOL_NAMES`. The four write tools never appear, and no code here
  may name `build_write_tools`, `build_default_registry` or a write tool (a test checks this). Write-capable
  MCP is D3 and is deferred.
- Every call goes, in order: token re-check, role check (`TOOL_MIN_ROLE`), rate limit, tenant binding,
  `ToolRegistry.execute`, audit row, then data or a safe error.
- The tenant comes from `MCP_TENANT_ID` on the server, never from a tool argument. No tool takes a tenant.
  Layering rule: the word `tenant_id` stays out of `integrations/`; bind the tenant through `current_tenant`.
- Every tool needs bounded input: id pattern and length, number ranges, enums as `Literal`. A new tool needs an
  entry in `TOOL_MIN_ROLE`, a bound on each argument and tests for invalid input and cross-tenant access.
- Errors reaching the client are short and generic. Details go to the server log (stderr); stdout is the
  protocol channel and must stay clean. Audit rows hold argument names, never values.
- Never commit an `MCP_ACCESS_TOKEN`, a JWT secret or a Claude Desktop configuration holding either.
