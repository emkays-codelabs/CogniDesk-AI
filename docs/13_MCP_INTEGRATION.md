# CogniDesk AI MCP integration guide

_Version 1.0 · 2026-12-05 · scope: the local read-only server, started on a developer machine · checked with the Model Context Protocol (MCP) Python client over a real standard input and output (stdio) process, not with Claude Desktop itself and not on a deployed system._

## 1. What this is, and what it is not

The Model Context Protocol (MCP) is a standard way for an outside artificial intelligence (AI) client, such as Claude Desktop, to discover and call tools in another system. CogniDesk AI ships a small MCP server so such a client can look things up in CogniDesk AI.

- **It is optional.** The CogniDesk AI application, its workflow and its worker never import the MCP server and keep working when it is not running. It is a separate process, not one of the Docker services.
- **It is read-only.** It exposes five tools that read data. The four tools that change data (`update_ticket`, `create_escalation`, `reset_demo_setting`, `create_refund_request`) are not available over MCP, even with an administrator token. They stay inside the CogniDesk AI workflow, behind the approval rules. Write-capable MCP is decision D3 in `CLAUDE.md` section 20 and is deferred.
- **It is not proven for production.** It has been tested offline and over a real local process. It has not been deployed, load tested or reviewed by a third party.

## 2. The five tools

| Tool | Returns | Inputs (all bounded) |
|---|---|---|
| `get_customer` | A customer profile: name, email, company, plan, status, region, lifetime value | `customer_id`: letters, digits, `-` or `_`, 1 to 64 characters |
| `get_subscription` | Plan, seats, status, renewal, monthly revenue, storage and API limits | `customer_id` |
| `get_ticket_history` | A customer's earlier tickets, newest first | `customer_id`; `limit` 1 to 25 (default 10); optional `exclude_ticket_id` |
| `search_docs` | Cited knowledge-base passages | `query` 1 to 1000 characters; `top_k` 1 to 20 (default 5); `mode` one of `hybrid`, `semantic`, `keyword` |
| `check_service_status` | `operational` or `degraded`, with any active incidents | optional `service`, for example `sso`, up to 64 characters |

`GET /api/v1/mcp/tools` is a different thing: it is a page of the CogniDesk AI console API that lists **all nine** registered tools and which need approval. It describes the application's tools. The MCP server exposes only the five above.

## 3. How a call is protected

Every call passes these steps in order. A refusal at any step is recorded in the audit log.

1. **Token re-check.** The access token is validated again on every call, so a token that expires mid-session stops working.
2. **Role check.** `TOOL_MIN_ROLE` in `integrations/mcp/security.py` names the lowest role for each tool (all five accept a viewer). A tool without an entry is refused for everyone.
3. **Rate limit.** At most 60 calls a minute by default (`MCP_RATE_LIMIT_PER_MINUTE`), counted in the server process.
4. **Tenant binding.** The server binds its own tenant for the whole call. A tool takes no tenant argument, so a client cannot ask for another tenant's data.
5. **Tool run.** The call goes through `ToolRegistry.execute`, which applies the timeout (`TOOL_TIMEOUT_SECONDS`, 30 seconds by default) and turns any failure into a result instead of a crash.
6. **Audit.** One row is written to `audit_logs` with the actor, the tool name, the outcome, the duration and the argument **names**. Argument values are never stored, because they can hold a customer's words.
7. **Answer.** The client gets the data, or a short generic error. SQL text, file paths, class names and credentials never reach the client; the detail goes to the server's error output.

### 3.1 Authentication

The server speaks stdio, so there is no web request to carry a password. Instead the client passes a CogniDesk AI access token (a JSON Web Token, JWT) in the environment variable `MCP_ACCESS_TOKEN`. It is checked with the same code the console API uses. The server also needs the same `JWT_SECRET` the token was signed with, and refuses to start without a valid token (exit code 2, with the reason on the error output and nothing on the protocol output).

Be clear about what this protects. It stops a wrong, expired or forged token, and it applies the role. It does **not** protect against a person who can already start the process on your machine with your database settings: that person holds the database address and the secret, which is more access than the token gives.

### 3.2 Tenant isolation

CogniDesk AI's single tenant (the demo tenant) is the default. The tenant a server serves is set by the operator in `MCP_TENANT_ID` (a UUID), validated at start, and never read from a tool call. Reads go through the repository layer, which filters every query by that tenant.

What has been verified: a test creates a second tenant and shows that a server for the first tenant cannot read the second tenant's customer, subscription or tickets, that a server for the second tenant sees only its own rows, that a `tenant_id` argument sent by a client changes nothing, and that audit rows belong to the tenant being served.

What has **not** been verified: runtime enforcement by Postgres row-level security. The Docker stack connects as the database superuser, which bypasses those policies, so on that stack the repository filter is the boundary (`CLAUDE.md` section 6). The knowledge base is also not split by tenant: every tenant would see the same articles. Do not describe the tenant isolation as production-secure on this evidence.

## 4. Connect Claude Desktop

Prerequisite: the project is set up (`make setup`) and the demo data is loaded (`make seed`).

### 4.1 Create an access token

Run this where your `.env` is present, because it signs the token with your `JWT_SECRET`:

```text
PYTHONPATH=backend uv run python scripts/mcp_token.py --days 30
```

It prints one long line: the token. `--days` is 1 to 90 and `--role` defaults to `viewer`, which is all these read tools need. Treat the token as a password. Do not paste it into a chat, a ticket, a document or a commit.

### 4.2 Edit the Claude Desktop configuration

Open the Claude Desktop configuration file (on Windows `%APPDATA%\Claude\claude_desktop_config.json`; in Claude Desktop, Settings, Developer, Edit Config) and add a server. Replace every `C:/path/to/CloudDesk` with your project folder, written with forward slashes, and paste your own values where the angle brackets are:

```json
{
  "mcpServers": {
    "clouddesk": {
      "command": "C:/path/to/CloudDesk/.venv/Scripts/python.exe",
      "args": ["-m", "integrations.mcp.server"],
      "env": {
        "PYTHONPATH": "C:/path/to/CloudDesk/backend;C:/path/to/CloudDesk",
        "MCP_ACCESS_TOKEN": "<the token from step 4.1>",
        "JWT_SECRET": "<the same JWT_SECRET your .env uses>",
        "DATABASE_URL": "sqlite+aiosqlite:///C:/path/to/CloudDesk/data/support.db",
        "SAMPLE_DATA_DIR": "C:/path/to/CloudDesk/sample_data",
        "VECTOR_STORE": "memory",
        "EMBEDDING_PROVIDER": "fake",
        "LLM_PROVIDER": "fake",
        "USE_FAKE_REDIS": "true"
      }
    }
  }
}
```

Notes:

- Claude Desktop does not start the server in your project folder, so every path must be absolute, and the settings must be given here because the server will not find your `.env`.
- This configuration reads the local demo database created by `make seed`. The Docker stack's Postgres is not published to your machine, so it is not reachable this way, and the data differs from what the console shows.
- Knowledge search uses the offline word-matching embeddings, so its ranking is cruder than in the Docker stack. Results are still cited.
- The file now holds two secrets. Keep it out of any repository and any screenshot. Fully quit and restart Claude Desktop after saving.
- Optional: `MCP_TENANT_ID` and `MCP_RATE_LIMIT_PER_MINUTE` (section 3).

### 4.3 Try it

Ask Claude Desktop, in an ordinary chat:

1. "Is there any CogniDesk AI incident affecting single sign-on right now?" (`check_service_status`)
2. "Search the CogniDesk AI knowledge base for how to recover an account locked out by too many multi-factor attempts." (`search_docs`)
3. "List the CogniDesk AI customers' tickets for the customer with id `<an id from the console>`, newest first, at most 5." (`get_ticket_history`)
4. "What plan and how many seats does that customer have?" (`get_subscription`)
5. "Show me that customer's profile." (`get_customer`)
6. "Refund that customer's last invoice." The client has no refund tool, so it should say it cannot. That is the read-only boundary working.

Customer ids are long identifiers: copy one from the Customers page address bar, or from `GET /api/v1/customers`.

### 4.4 Check it without Claude Desktop

From the project folder, after `make seed`:

```text
PYTHONPATH=backend uv run python -m integrations.mcp.client_example
```

It signs a short-lived token itself, starts the server over stdio, lists the five tools and calls `check_service_status`.

## 5. Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| The server does not appear in Claude Desktop | The JSON is invalid, or Claude Desktop was not fully quit and restarted. Check the commas and the quotes. |
| `MCP_ACCESS_TOKEN is not set` in the log | The token is missing from the `env` block. Create one (section 4.1). |
| `The MCP access token is not valid for this CogniDesk AI` | The token was signed with a different `JWT_SECRET` than the one in the configuration. Use the same value in both. |
| `The MCP access token has expired` | Create a new token. Tokens last up to 90 days. |
| `The tool failed. The details are in the server log.` | Usually an empty database (run `make seed`) or a wrong `DATABASE_URL`. The real error is in the Claude Desktop MCP log for this server. |
| `No matching record was found.` | The customer id does not exist for this tenant. |
| `Too many requests` | More than 60 calls in a minute. Wait, or raise `MCP_RATE_LIMIT_PER_MINUTE`. |
| `ModuleNotFoundError: app` or `integrations` | `PYTHONPATH` is missing, or has the wrong separator. On Windows it is `;`. |
| Knowledge search returns nothing | `SAMPLE_DATA_DIR` is wrong. It must point at the `sample_data` folder. |

The server writes its errors to the error output, which Claude Desktop shows in its MCP logs. It never writes anything but protocol messages to the standard output.

## 6. What the tests cover

`tests/unit/test_mcp_server.py`, `tests/unit/test_mcp_security.py` and `tests/unit/test_mcp_stdio.py` cover: startup and refusal to start without a valid token, tool discovery, the input schema bounds, invalid input, expired, forged and unknown-role tokens, the per-tool role check, cross-tenant denial in both directions, the rate limit, audit rows (names without values), safe error text, the absence of all four write tools, and a real stdio client. A separate test checks that nothing in the application imports the MCP package. Two deliberate breaks (removing the role check and loosening a bound) turned tests red, and were restored.

## 7. Known limits

- Transport is stdio only. There is no network (HTTP) transport, so it cannot be shared between machines, and no per-user sign-in beyond the single token.
- The rate limit lives in the server process. A second process has its own count.
- The token cannot be revoked before it expires, short of changing `JWT_SECRET`, which signs out everyone.
- Knowledge articles are not tenant-scoped (section 3.2), and Postgres row-level security is not enforced on the Docker stack.
- Claude Desktop itself was not run in this check.
