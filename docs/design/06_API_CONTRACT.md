# Project 1 – Backend API Contract (v1)

_Last updated: 2026-12-06 18:24 +0530_

Base uniform resource locator (URL): `http://localhost:8000` (environment `NEXT_PUBLIC_API_URL`). All routes below are prefixed with `/api/v1`
except the health routes. All non-auth routes require `Authorization: Bearer <jwt>`.
Every response carries `X-Request-ID`. A caller-supplied value is echoed when it is 1–128 characters
from `A-Za-z0-9._:-`; any other value is replaced with a universally unique identifier (UUID). Cross-Origin Resource Sharing (CORS) exposes `X-Request-ID`.
Errors: `{ "detail": string }` with proper Hypertext Transfer Protocol (HTTP) status.

This is the v1 surface. The upstream low-level design (LLD) §4 also specifies routes this contract does not carry — an
editable approval decision, customer feedback, analytics, the widget session and the
Server-sent events (SSE) stream. Each is listed under “Upstream Must requirements with no CogniDesk AI requirement” in
`PLAN.md` and needs a decision before it is added here.

**Built and planned.** Built today: health, auth, dashboard, tickets (list, create, read, `/reply`,
`/request-info`, `/escalate`, PATCH), customers (and `DELETE /customers/{id}/memory`), knowledge, audit, settings, `/mcp/tools`, `/analytics/summary` and `/policies`. **Planned, not built
yet** (marked below): `/tickets/{id}/run`, `/workflow` and `/events` (Phase 10), `/approvals` (Phase 11),
`/escalations` (P11-6) and `/agents` (P10-7). The Workflow state and Approvals shapes describe those planned routes.

## Health (no prefix, no auth)
| Method | Path | Response |
|---|---|---|
| GET | `/health` | 200 `{status:"ok", service, version, environment}` |
| GET | `/health/live` | 200 `{status:"alive"}`. No dependency I/O. |
| GET | `/health/ready` | 200 `{status:"ready", checks:{database, redis, vector_store, llm}}` when every check is `ok`. 503 `{status:"degraded", checks:...}` otherwise. Each check is `{status:"ok"|"error", detail?}`. Details never include URLs, passwords, or application programming interface (API) keys. |

## Auth
| Method | Path | Body | Response |
|---|---|---|---|
| POST | `/auth/demo-login` | `{email?: string, role?: "admin"|"agent"|"viewer"}` | `{access_token, token_type:"bearer", user: User}` (only when `DEMO_MODE=true`, else **404**) |
| GET | `/auth/me` | – | `User` |

`User = { id, email, full_name, role, avatar_url? }`

`demo-login` needs `email` or `role` (**422** otherwise). It looks the user up among the seeded profiles (`admin@`, `sam.agent@`, `vic.viewer@cognidesk.demo`); an unknown email, or an email and role that name different users, is **401**. The token lasts 8 hours, `sub` is the profile id, and no server secret is ever returned. `/auth/me` is **401** for a missing, bad or expired token.

## Analytics
`GET /analytics/summary` (any role) → `{ tickets: { total, by_status, by_channel }, workflow: { runs, by_status, avg_duration_seconds, cost: { total_tokens, usd, runs_with_verified_price, runs_without_verified_price } }, approvals: { by_status, refund_requests }, escalations: { by_team } }`. Counted from the platform's own tables over the most recent 500 runs; a run whose model has no verified price is counted in `runs_without_verified_price` and left out of `usd`.

## Policies
`GET /policies` (any role) → `{ tools: { name, description, risk: "low"|"medium"|"high"|"prohibited", requires_approval, prohibited, registered }[], limits: { refunds_require_approval, max_refund_without_approval, approval_timeout_minutes, tool_timeout_seconds } }`. Read only. A prohibited tool is never registered and never runs, whatever the approval.

## Dashboard
`GET /dashboard/summary` → `{ open_tickets, resolved_today, pending_approvals, escalations_open, avg_resolution_minutes, by_severity:{low,medium,high,critical}, by_category:{[category]:number}, recent_tickets: TicketSummary[], agent_activity: WorkflowEvent[] }`

## Tickets
| Method | Path | Notes |
|---|---|---|
| GET | `/tickets?status=&severity=&search=&page=1&page_size=20` | `{ items: TicketSummary[], total, page, page_size }`, newest first. `search` matches subject or ticket number, case-insensitively. `page` is at least 1 and `page_size` 1–100, else **422**. Any authenticated role may read |
| POST | `/tickets` | body `{ customer_id, subject, body, channel?: "email"|"chat"|"web"|"api" }` (`channel` defaults to `"web"`; `subject` 1–300 characters, `body` non-empty; unknown keys are **422**) → **201** `Ticket` (also creates first `ticket_messages` row; does **not** start the workflow; unknown `customer_id` is **404**). The first message has role `customer` and the customer's name as author |
| GET | `/tickets/{id}` | `TicketDetail`; **404** `{ "detail": "Ticket not found" }` for an unknown id. `history` is the customer's other tickets, newest first, at most 10 |
| POST | `/tickets/{id}/run` | **Planned (P10-5).** Starts the LangGraph workflow (background task). **202** `{ workflow_id, status:"running" }`. **409** when the ticket is already `waiting_on_approval` |
| GET | `/tickets/{id}/workflow` | **Planned (P10-5).** `WorkflowState` (latest run) |
| GET | `/tickets/{id}/events` | **Planned (P10-6).** `WorkflowEvent[]` (node transitions, tool calls, timings) |
| POST | `/tickets/{id}/reply` | body `{ body: string, internal?: boolean }` → `TicketMessage` (sends the final/edited reply; role `agent`) |
| POST | `/tickets/{id}/request-info` | body `{ questions: string[] }` → `TicketMessage` and ticket status `waiting_on_customer` |
| POST | `/tickets/{id}/escalate` | body `{ reason, priority?: "normal"|"urgent" }` → `Escalation` |
| PATCH | `/tickets/{id}` | body `{ status?, severity?, assigned_to? }` → `Ticket` |

The three action POSTs (`/reply`, `/request-info`, `/escalate`) return **201**; `PATCH` returns **200**; an unknown ticket is **404**. Mutating ticket routes (`POST /tickets`, `/run`, `/reply`, `/request-info`, `/escalate`, and `PATCH`) require role `agent` or `admin`. A `viewer` receives **403**.

Types:
```ts
type TicketStatus = "new"|"in_progress"|"waiting_on_customer"|"waiting_on_approval"|"escalated"|"resolved"|"closed";
type Severity = "low"|"medium"|"high"|"critical";
type Category = "login_issue"|"billing"|"api_failure"|"workspace_permissions"|"storage_quota"|"integration"|"feature_request"|"account"|"security"|"other";

TicketSummary = { id, ticket_number, subject, status, severity: Severity|null, category: Category|null, customer_id, customer_name, channel, created_at, updated_at, escalation_required:boolean, approval_status: "not_required"|"pending"|"approved"|"rejected" }
Ticket = TicketSummary & { body, assigned_to?, resolved_at?, tags: string[] }
TicketMessage = { id, ticket_id, role: "customer"|"agent"|"system"|"ai", author_name, body, internal:boolean, attachments: {name,url,size}[], created_at }
TicketDetail = Ticket & { messages: TicketMessage[], customer: Customer, subscription: Subscription|null, history: TicketSummary[], workflow: WorkflowState|null, resolution_actions: ResolutionAction[], escalation: Escalation|null }
```

## Schema source and frontend types
The Pydantic models for the ticket and customer shapes above live in `backend/app/schemas/`
(`ticket.py`, `ticket_detail.py`, `customer.py`, `workflow.py`; enums in `common.py`). `TicketDetail.workflow`
is typed as the full `WorkflowState` (P9-1), which keeps extra keys. `frontend/lib/types.ts` will mirror this contract
when the typed client lands (P12-2); `frontend/` has only the app shell today, so the contract and the schemas
are the source.

## Workflow state (what the right-hand panel renders)

The full `WorkflowState` model exists in `backend/app/schemas/workflow.py` (P9-1). No route fills it yet: `TicketDetail.workflow` is `null` until the graph (Phase 10) runs, and `/workflow` is planned.
```ts
WorkflowState = {
  workflow_id, ticket_id, status: "running"|"waiting_for_approval"|"completed"|"failed"|"escalated",
  current_node: string|null,
  completed_nodes: string[],            // ordered e.g. ["understand_ticket","classify_severity",...]
  classification: { category: Category, intent: string, summary: string, confidence: number } | null,
  severity: Severity | null,
  severity_reason: string | null,
  customer_context: { customer: Customer, subscription: Subscription|null, workspace: Workspace|null, previous_tickets: TicketSummary[], memory_notes: string[] } | null,
  retrieved_docs: Evidence[],           // { id, title, source, snippet, score, passage?, url?, article_id?, strength? }  strength: "strong" | "partial"; snippet ends in an ellipsis when cut, passage is the whole text; fewer than top_k hits, or none, when evidence is thin
  previous_cases: { ticket_number, subject, resolution_summary, similarity }[],
  diagnosis: { problem: string, probable_causes: string[], troubleshooting_steps: string[], confidence: number } | null,
  resolution_plan: { summary: string, customer_response: string, internal_notes: string, actions: PlannedAction[] } | null,
  actions: ResolutionAction[],          // executed / pending actions
  risk: { level: "low"|"medium"|"high", reasons: string[] } | null,
  escalation_required: boolean,
  escalation_reason: string|null,
  approval_status: "not_required"|"pending"|"approved"|"rejected",
  approval_request_id: string|null,
  final_response: string|null,
  ticket_summary: string|null,
  errors: string[],
  started_at, finished_at?, duration_ms?, token_usage: { prompt_tokens, completion_tokens, total_tokens, estimated_cost_usd, cost_basis }  cost_basis: "none" | "actual" | "estimated" | "unavailable" (unavailable = no verified price; the cost is not a total)
}
PlannedAction = { tool: string, arguments: object, requires_approval: boolean, description: string }
ResolutionAction = { id, ticket_id, tool, arguments: object, status: "planned"|"pending_approval"|"approved"|"executed"|"rejected"|"failed", result: object|null, requires_approval, created_at, executed_at? }
WorkflowEvent = { id, workflow_id, ticket_id, event_type: "node_started"|"node_completed"|"tool_called"|"llm_called"|"approval_requested"|"approval_resolved"|"error"|"workflow_completed", node: string|null, tool: string|null, message: string, duration_ms: number|null, payload: object, created_at }
```

## Approvals (human-in-the-loop) - planned, not built (Phase 11)
| Method | Path | Notes |
|---|---|---|
| GET | `/approvals?status=pending` | `ApprovalRequest[]` |
| GET | `/approvals/{id}` | `ApprovalRequest` |
| POST | `/approvals/{id}/approve` | body `{ note?: string }` → resumes the paused workflow; returns `{ approval: ApprovalRequest, workflow: WorkflowState }` (role `admin` or `agent`). **409** when the run is not paused |
| POST | `/approvals/{id}/reject` | body `{ note?: string }` → resumes workflow on the rejection branch (escalates). **409** when the run is not paused. A `viewer` receives **403** on approve and reject |

`ApprovalRequest = { id, ticket_id, ticket_number, workflow_id, action: PlannedAction, risk_level, reason, requested_by: "ai", status: "pending"|"approved"|"rejected", decided_by?, decision_note?, created_at, decided_at? }`

## Customers
| Method | Path |
|---|---|
| GET | `/customers?search=&page=&page_size=` → `{items: Customer[], total, page, page_size}` |
| GET | `/customers/{id}` → `CustomerDetail = Customer & { subscription, workspace, tickets: TicketSummary[], memory: CustomerMemory[] }` |
| DELETE | `/customers/{id}/memory` (admin) → `MemoryErasure = { customer_id, rows, vectors }`; deletes every note and vector for that customer, audited, 404 for an unknown customer, 403 for agent and viewer |

```ts
Customer = { id, name, email, company, plan_name, status: "active"|"trial"|"past_due"|"churned", created_at, region, lifetime_value }  // company and region may be ""
Subscription = { id, customer_id, plan: "free"|"pro"|"business"|"enterprise", seats, status: string, renews_at: string|null, mrr, storage_quota_gb, storage_used_gb, api_rate_limit }
Workspace = { id, customer_id, name, member_count, storage_used_gb, integrations: string[], sso_enabled: boolean }
CustomerMemory = { id, customer_id, memory_type: "preference"|"past_issue"|"troubleshooting"|"note", content, source_ticket_id?, confidence?: number|null, created_at }
```

## Knowledge base
| Method | Path |
|---|---|
| GET | `/knowledge/articles?search=&category=` → `Article[]` |
| GET | `/knowledge/articles/{id}` → `Article & { content }` |
| POST | `/knowledge/search` body `{ query, top_k?: 5, mode?: "hybrid"|"semantic"|"keyword" }` → `{ results: Evidence[], mode, took_ms }` |
| POST | `/knowledge/reindex` (admin) → `{ indexed: number }` |
| GET | `/knowledge/overview` → `{ documents: {total, indexed, processing, queued, failed}, built_in_articles, chunks_indexed, recent_jobs: Job[], retrieval }` |
| GET | `/knowledge/config` → read-only retrieval settings (embedding model and dimensions, collection, chunk window and overlap, upload limit, formats, worker mode) |
| POST | `/knowledge/documents` (agent, multipart `file`, optional `category`) → 202 `{ document, job_id }`. 400 invalid or unsupported file, 413 over `MAX_UPLOAD_MB`, 409 duplicate content (header `X-Existing-Document`) |
| GET | `/knowledge/documents?status=&search=&page=&page_size=` → `Page<Document>` |
| GET | `/knowledge/documents/{id}` → `Document & { content_hash, extracted_text, latest_job }` |
| GET | `/knowledge/documents/{id}/chunks` → `{ id, ordinal, heading, text }[]` |
| DELETE | `/knowledge/documents/{id}` (admin) → 204; removes the file, the chunks and the vectors |
| POST | `/knowledge/documents/{id}/reprocess` (agent) → 202 `{ job_id }` |
| GET | `/knowledge/jobs?status=&document_id=&page=&page_size=` → `Page<Job>` |
| GET | `/knowledge/jobs/{id}` → `Job` |
| POST | `/knowledge/jobs/{id}/retry` (agent) → 202 `{ job_id }`; 409 unless the job failed |

`Article = { id, slug, title, category, tags: string[], summary, updated_at }`

`Document = { id, title, filename, file_type: "pdf"|"docx"|"txt"|"md", size_bytes, category, status, version, chunk_count, error, uploaded_by, created_at, updated_at }`. `status` runs `queued`, `extracting`, `chunking`, `embedding`, `indexing`, `verifying`, then `indexed`, or `failed`. A document is `indexed` only after its chunk is read back from the vector store. `Job = { id, document_id, document_title, status: "queued"|"running"|"done"|"failed", stage, attempts, error, started_at, finished_at, created_at }`.

## Escalations - planned, not built (P11-6)
| Method | Path |
|---|---|
| GET | `/escalations?status=` → `Escalation[]` |
| PATCH | `/escalations/{id}` body `{ status: "open"|"acknowledged"|"resolved", note? }` |

`Escalation = { id, ticket_id, ticket_number, reason, priority, status: "open"|"acknowledged"|"resolved", created_by: string /* "ai" or the acting user */, assigned_team, created_at, resolved_at? }`

## Agents (observability page) - planned, not built (P10-7)
`GET /agents` → `{ agents: AgentInfo[], graph: { nodes: {id,label}[], edges: {source,target,label?}[] }, recent_runs: WorkflowState[], stats: { runs_total, runs_completed, runs_failed, avg_duration_ms, total_tokens, total_estimated_cost_usd, cost_basis } }`
`AgentInfo = { name, role, description, tools: string[], last_run_at?, runs: number, avg_duration_ms: number }`

## Audit
`GET /audit?page=&page_size=&actor=&action=` → `{ items: AuditLog[], total }`
`AuditLog = { id, actor, actor_type: "user"|"agent"|"system", action, resource_type, resource_id, details: object, request_id, created_at }`

## Settings
`GET /settings` → `{ demo_mode, environment, llm: {llm_provider, llm_model, embedding_provider, embedding_model, api_key_configured, tracing}, vector_store, redis: "real"|"fake", database: "sqlite"|"postgres", approval_policy: { refunds_require_approval, max_refund_without_approval, approval_required_tools: string[] } }`
`GET /mcp/tools` → `{ tools: {name, description, requires_approval, prohibited}[] }` (Model Context Protocol (MCP) tool introspection; built, any signed-in role). It lists all nine registered application tools; the separate MCP server exposes only the five read tools (`docs/13_MCP_INTEGRATION.md`)
