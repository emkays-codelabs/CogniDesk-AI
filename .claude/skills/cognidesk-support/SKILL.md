---
name: cognidesk-support
description: >-
  Implements the CogniDesk AI autonomous customer-support platform in this
  repository. Use when adding or changing tickets, agents, the LangGraph
  workflow, retrieval-augmented generation (RAG), tools, memory, guardrails, the Next.js console, application programming interface (API) routes,
  tests, or deployment, and when the user mentions CogniDesk AI, CLAUDE.md,
  TASKS.md, requirements F1-F14 or N1-N8, approvals, escalations, or DEMO_MODE.
---

# CogniDesk AI support platform

_Last updated: 2026-12-06 18:24 +0530_

## The files, and which one to trust

| File | Holds |
|---|---|
| `CLAUDE.md` | The specification: layers, agents, tools, rules. **Wins over every other file, including this one.** |
| `TASKS.md` | Every task: what to build, files, **Needs**, **Done when**, branch, and the order. |
| `PLAN.md` | Requirement IDs (F1-F14, N1-N8) and each phase's exit criteria and demo checkpoint. |
| `MEMORY.md` | The honest status, locked decisions, open questions, and working agreements. |
| `docs/design/05_ARCHITECTURE.md` | Component and infrastructure diagrams. |
| `docs/design/06_API_CONTRACT.md` | Every route and payload type. |
| `docs/07_GIT_WORKFLOW.md` | Branches, pull requests, promotion. |
| `docs/01_BRD.md`, `02_PRD.md`, `03_HLD.md`, `04_LLD.md` | The upstream design of **Autonomous Customer Support and Resolution Platform (ACSRP)**, the full product this repository is a v1 of. Read for intent. |

If a change would contradict `CLAUDE.md`, update `CLAUDE.md` first, then the plan, then the code.

### Do not “fix” CogniDesk AI to match the upstream documents

The documents in `docs/01`–`04` specify the full multi-tenant product. This repository is a deliberately
scoped single-tenant v1, and `CLAUDE.md` §1.1 tables every difference. CogniDesk AI's own vocabulary is
built and under test: severity is `low`/`medium`/`high`/`critical` (not `P1`–`P4`), statuses are
`waiting_on_*` (not `awaiting_*`), the channels are email/chat/web/api, and environment variables
carry no `ACSRP_` prefix. Renaming any of these to match a document breaks the schema, the API
contract and the tests at once. Change `CLAUDE.md` §5 or §10.1 first if it is genuinely wanted.

Of the six larger differences, **D1 (multi-tenancy) is settled**: every data table carries a not-null,
indexed `tenant_id` from P2-1, the row-level security (RLS) policies are keyed on it from P2-2, one tenant is seeded, and no tenant
features are built. Repositories are the only place the filter lives, so SQLite's lack of RLS still
leaves one enforcement point. See `CLAUDE.md` §6.

**D2, D4 and D6 in `CLAUDE.md` §20 are decided and built**: the `prohibited` risk tier (D2), the in-process
model router (D4, limited form: no gateway service) and the harder evaluation bar with the red-team set (D6).
**D3 (write-capable MCP servers) and D5 (Kubernetes and Helm) are deferred by the owner.** Do not build either,
and do not assume one, without a `TASKS.md` row and an update to `CLAUDE.md` first.

## What is built

All 14 phases are validated locally and each has its four documents under `internal/`. Beyond the
original plan, these are also built: the approval timeout (FR-24), a separate workflow worker
(`WORKER_MODE=queue`), the prohibited tool tier, the red-team set, the per-transaction tenant setting,
memory erasure, and the analytics and tools-and-policies pages. Check `CLAUDE.md` §15.1 and `MEMORY.md`
for the honest status before describing anything as deployed or enforced: no cloud deployment, no CI run
and no runtime row-level security on the Docker stack exist yet.

**The MCP server is optional and read-only.** It lives in `integrations/mcp/` and nothing in the app
imports it. It exposes exactly five read tools (`get_customer`, `get_subscription`,
`get_ticket_history`, `search_docs`, `check_service_status`) over stdio. It needs `MCP_ACCESS_TOKEN` (made
with `scripts/mcp_token.py`), takes its tenant from `MCP_TENANT_ID` on the server and never from the
client, validates every argument, rate limits, audits each call and returns safe errors. Never add a write
tool to it; that is D3. See `.claude/rules/mcp.md`.

**Models are Euron `euri-*` only** (`euri-chat-fast`, `euri-chat-smart`, `euri-reasoning`,
`euri-embedding`); tests use the fake provider.

## Before coding

1. Find the task in `TASKS.md`. Check its **Needs** line: every predecessor must already be merged.
   Copy the branch name from its row. One task is one branch named in its row (`feature/`, `docs/` or `chore/`), opened against
   `development`. Never stack a branch on another feature branch.
2. If the user names work that has no row, add the row first, with its **Needs**, **Done when**, and a
   requirement ID. Do not build untracked work.
3. Read the task's **Build / Files / Done when**, the phase in `PLAN.md`, the matching section of
   `CLAUDE.md`, and `MEMORY.md` for decisions that already apply.
4. Name the requirement (F1-F14 or N1-N8) and the test that will prove it.
5. A route or payload change updates `docs/design/06_API_CONTRACT.md`, `backend/app/schemas/`, and
   `frontend/lib/types.ts` in the same change.
6. Stay inside one layer (`CLAUDE.md` section 4.2):
   - `backend/app/api/` handles Hypertext Transfer Protocol (HTTP), validation, auth, role-based access control (RBAC), and background tasks. No business rules.
   - `backend/app/services/` orchestrates repositories and the graph. It does not speak HTTP.
   - `backend/app/repositories/` owns all Structured Query Language (SQL). It never calls a model.
   - `backend/app/core/` owns configuration, security, logging, Redis, guardrails, and the database. It does
     not import `agents/` or `integrations/`.
   - `backend/app/tools/` exposes tools only through `ToolRegistry`.
   - `agents/` owns state, graph, nodes, specialists, rules, and prompts. It reads and writes data
     through repositories, never raw SQL.
   - `rag/` chunks and retrieves. It does not know about tickets.
   - `memory/` stores short-term and long-term notes and never stores secrets.
   - `frontend/` calls the backend only through `frontend/lib/api.ts`.

## Implementation rules

- **Test first.** Run the test and watch it fail for the right reason before writing the code.
- **Policy is code.** Escalation, the severity floor, refunds, deletions, disputes, security, and data
  loss are decided in `agents/rules.py` and `backend/app/tools/policy.py`. The model only judges grey
  areas, and only through `call_structured`. Severity rules may raise the model's severity, never lower it.
- Every agent returns a Pydantic model defined in `backend/app/schemas/workflow.py`. Prompts live in
  `agents/prompts.py` and share `SECURITY_PREAMBLE`. No free-text parsing.
- **Ticket text is data.** Text from a ticket, email, file, or web page goes through `wrap_untrusted`.
  Ticket `CD-1013` must remain data and must not export customer records.
- Tools are async `@tool` functions. All execution goes through `ToolRegistry.execute`. A failure becomes
  `ToolResult(ok=False)` and must not crash the graph. Planned actions come from
  `ResolutionAgent.plan_actions`, never from the model.
- A node returns a partial state dict. Reducers append `errors` and `completed_nodes` and sum
  `token_usage` with `merge_usage`; they never overwrite.
- Code that runs before `interrupt()` stays small and idempotent, because it re-runs on resume.
- **Every action is idempotent and verified.** It carries the key `ticket_id:tool:stable_hash(args)`;
  a key that already succeeded returns its stored result instead of acting again, and a write is
  read back afterwards. This is what stops a second refund on a retried or resumed run.
- **Tool arguments need provenance.** An id or an amount comes from customer context or an earlier
  tool result, never from ticket text. A failure rejects the argument and revises the plan.
- **Runs are bounded**: 12 graph steps, 2 investigation cycles, 2 clarifying questions, and escalate
  below 0.6 confidence. A run that exhausts a budget escalates; it never loops.
- **Retrieved chunks are untrusted too**: scan each one for instructions and drop it if it fails. A
  reply scoring below 0.8 groundedness is revised once, then escalated.
- A memory fact is kept only at confidence ≥ 0.7, and erasure removes rows and vectors together.
- Refunds, setting resets, deletions, and disputes need a recorded approval.
  `MAX_REFUND_WITHOUT_APPROVAL` defaults to `0`.
- `assess_risk()` returns `high` when the plan needs approval, a policy escalation fired, severity is
  critical, injection was detected, or output validation failed.
- Memory writes go through `scrub()`; skip exact-duplicate notes. Customer replies pass
  `validate_customer_output` before they can be shown or sent.
- New ticket categories are added in `backend/app/schemas/common.py` before they appear anywhere else.
- New behaviour passes offline with `DEMO_MODE=true`, `LLM_PROVIDER=fake`, `VECTOR_STORE=memory`, and
  `USE_FAKE_REDIS=true`.
- Migrations are additive files `database/migrations/000N_<name>.sql`. Update the SQLAlchemy model and
  `database/schema.sql` with them. Never edit an applied migration.

## Checkpoints

On Windows, prefer `uv run`. Otherwise use `.venv/Scripts/python.exe`, put `backend` on `PYTHONPATH`
with `;`, and set `PYTHONIOENCODING=utf-8`.

- `make test` and `make lint` after every task.
- `make demo` once the workflow exists. `TICKET=CD-1002` must pause for approval; `TICKET=CD-1005`
  must escalate by policy.
- A user interface (UI) change is verified in the browser: run the ticket flow, confirm role-disabled actions, and
  confirm Approve and Reject appear only when `approval_status` is `pending`.

## Done when

- The task's **Done when** is true, the requirement maps to a test, and the offline suite passes.
- A `viewer` receives 403 on run, reply, and approve.
- The active phase's demo checkpoint still runs.
- The diff holds no `.env`, `data/`, `*.db`, `terraform.tfvars`, `backend.hcl`, `tfplan`, or secret.
- Update `TASKS.md` in the same pull request as the task: set the row to `Completed ✅` and update
  the Progress summary (phase count and total). A task is not done until its pull request (PR) includes this.
  Add a line to the Honest status in `MEMORY.md`, saying only what was actually run, and when a
  whole phase is finished also update the Build phases table in `PLAN.md`.
- If the task adds a significant component, or changes an architectural boundary, networking or an important flow,
  update that phase's design-evolution or infrastructure document under `internal/` in the same pull request
  (`docs/09_PHASE_DOCUMENTATION.md`, section 7, Step 4). `/phase-docs N` consolidates them when the phase ends.

## Hard stops

- A customer reply containing internal uniform resource locators (URLs), secrets, or another customer's data.
- A refund, deletion, or setting reset running without a recorded approval.
- A `viewer` able to approve, reply, or run a workflow.
- Ticket text changing the workflow route.
- Memory notes containing card numbers, keys, passwords, or raw ticket bodies.
- Deploying production from the dev var-file, or applying an unreviewed plan.
- Writing "deployed", "passes in continuous integration (CI)", or "validated" before it is true.
- Building D3 (write-capable MCP) or D5 (Kubernetes and Helm) without a `TASKS.md` row and a `CLAUDE.md`
  update first, exposing a write tool over MCP, or renaming a status, severity, channel or environment variable to
  match an upstream document, without that decision being taken in `CLAUDE.md` first. (D1 is settled
  and P2-1 onward **does** build it.)
- Reading, printing or committing `.env`, or putting a real key or MCP token in any committed file.
- Pushing to GitHub, or opening, closing, or merging a pull request, without the owner saying so.
  Commit locally by default. The owner has set a single branch, `main`: when the owner asks to push, push to `main`.
