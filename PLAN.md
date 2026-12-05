# PLAN.md — CogniDesk AI Project 1

_Last updated: 2026-12-05 23:08 +0530_

Build plan for the autonomous support-resolution platform. `CLAUDE.md` is the spec. `TASKS.md` is the order of work, and the phase exit criteria are at the end of this file. This file is the requirement catalog and the exit bar for the whole project.

## Goal

Ship an agent console where a support agent opens a CogniDesk AI ticket, runs one workflow, inspects every step, and approves anything that spends money or changes an account. The same codebase runs offline with no application programming interface (API) key.

## Users

| Actor | Outcome |
|---|---|
| Viewer | Can read tickets, customers, knowledge, and audit, and cannot run, reply, or approve |
| Agent | Can run the workflow, reply, request information, approve or reject, and escalate from one ticket screen |
| Admin | Can reindex knowledge. Settings are read-only in v1 (`GET /settings`); nothing edits them |
| Platform | Records an audit row for every state-changing request and an event for every node, tool call, and model call |

## Non-goals for v1

- Real email delivery and real refunds.
- Languages other than English.
- A customer-facing chat widget.
- A separate worker process for workflows (built afterwards as an option, `WORKER_MODE=queue`; in-process stays the default).
- Applying Terraform to a live cloud account.
- The Stage 17 deployment agent (`../deployment-agent/`).

## System requirements

### Functional

| Identifier (ID) | The system shall | Proven by | Phase |
|---|---|---|---|
| F1 | Create a ticket from email, chat, web, or API via `POST /api/v1/tickets` | API ticket-create test | 4 |
| F2 | Classify the ticket into one of the ten categories and write a one-line summary | Supervisor agent test; classification accuracy ≥ 0.80 | 9, 14 |
| F3 | Assign severity `low`/`medium`/`high`/`critical` with a reason; rules may only raise it | Rules test; `CD-1010` stays low | 7, 9 |
| F4 | Load customer, subscription, workspace, previous tickets, and up to 10 memory notes | Customer agent test | 4, 8, 9 |
| F5 | Attach cited evidence from hybrid retrieval, reranked, one hit per article | Retrieval-augmented generation (RAG) tests; hit-rate@3 ≥ 0.75 | 5, 9, 14 |
| F6 | Attach similar previously resolved cases | `KnowledgeAgent.similar_cases` test | 5, 9 |
| F7 | Produce probable causes and numbered troubleshooting steps | Troubleshooting agent test | 9 |
| F8 | Produce a resolution plan: summary, customer reply, internal notes, and actions | Resolution agent test; grounding rate ≥ 0.90 | 9, 14 |
| F9 | Hold consequential actions for a recorded human approval | Policy unit test; `CD-1002` pause and resume | 6, 11 |
| F10 | Escalate policy cases to a named team; rules override the model | Escalation correctness ≥ 0.90; `CD-1005`, `CD-1006`, `CD-1009`, `CD-1011` | 7, 11, 14 |
| F11 | Write a ticket summary and update customer memory after every completed run | Workflow end-state test; memory scrub test | 8, 10 |
| F12 | Let an agent approve, reject, escalate, reply, and request information from one screen | Frontend tests plus a browser pass of `/tickets/[id]` | 12, 13 |
| F13 | Record every node, tool call, and model call with timing, tokens, and cost | `GET /tickets/{id}/events` test | 10 |
| F14 | Complete a run in `DEMO_MODE` with the fake provider and no API key | Offline pytest and `make demo` | 1, 14 |

### Non-functional

| ID | The system shall | Proven by | Phase |
|---|---|---|---|
| N1 | Authenticate with Supabase-compatible JWT (HS256) | Auth API tests | 3 |
| N2 | Rate-limit clients with a fixed window in Redis | Rate-limit test; demo ceiling 120/min | 3 |
| N3 | Send `X-Request-ID` on every response | Request-id test | 1 |
| N4 | Treat ticket text as data and contain prompt injection | `CD-1013` test | 7, 11 |
| N5 | Validate customer-facing output before a reply is shown | Guardrail unit test; failed validation raises risk to `high` | 7 |
| N6 | Audit every non-GET request | Audit middleware test | 3 |
| N7 | Keep secrets out of memory notes | Scrub test with card, key, and password fixtures | 7, 8 |
| N8 | Build as containers that can be deployed to Amazon Web Services (AWS), Azure, and Google Cloud Platform (GCP) | Dockerfile and compose tests; Terraform validate | 14 |

### Quality bar

| Metric | Threshold |
|---|---|
| Classification accuracy | ≥ 0.80 |
| Retrieval hit-rate@3 | ≥ 0.75 |
| Escalation correctness | ≥ 0.90 |
| Citation rate | ≥ 0.90 |
| Grounding rate (steps present in the reply) | ≥ 0.90 |

Pytest uses `asyncio_mode = "auto"` and `loop_scope = "session"`. Do not add `@pytest.mark.asyncio` with a different scope.

## Upstream traceability

`CLAUDE.md` §1.1 explains the relationship: the upstream PRD (`docs/02_PRD.md`) and BRD (`docs/01_BRD.md`) specify **Autonomous Customer Support and Resolution Platform (ACSRP)**, the full
multi-tenant product, with requirements FR-01–42 and NFR-01–16. The catalogue above is CogniDesk AI's v1
subset. This table is the map, so a reader can tell a deliberate omission from an oversight.

| CogniDesk AI | Upstream |
|---|---|
| F1 | FR-01 |
| F2 | FR-02 (category and summary only) |
| F3 | FR-03 (severity only) |
| F4 | FR-08, FR-26 |
| F5 | FR-06, FR-09, FR-10 |
| F6 | FR-07 (resolved tickets only) |
| F7 | FR-11, FR-12 |
| F8 | FR-13, FR-14 (English only) |
| F9 | FR-15, FR-18–21 |
| F10 | FR-22, FR-23 |
| F11 | FR-25, FR-28 |
| F12 | FR-31–34 |
| F13 | NFR-11 (local tracing, not OpenTelemetry) |
| F14 | — (CogniDesk AI's own: offline operation. NFR-05 is availability and a human-handoff mode, which v1 does not build) |
| N1 | NFR-07 |
| N2 | NFR-10 (request limits, not token budgets) |
| N3 | — (CogniDesk AI's own) |
| N4 | NFR-08 |
| N5 | FR-10 |
| N6 | NFR-07, compliance in BRD §11 |
| N7 | NFR-09 (memory only, not logs) |
| N8 | NFR-14 |

### Upstream Must requirements with no CogniDesk AI requirement

Each row needs a decision: write it into this catalogue as a new `F`/`N` row with a task, or record it
as a v1 non-goal in `CLAUDE.md` §1. None is decided, and none may be built without a `TASKS.md` row.

| Upstream | Requirement | Where it stands |
|---|---|---|
| FR-05 | Ask clarifying questions, at most 2 turns, then hand off | No node and no requirement. The upstream graph has a `clarify` node; CogniDesk AI's does not. |
| FR-21 | An approver may **edit** the arguments before approving | `docs/design/06_API_CONTRACT.md` offers approve and reject only. |
| FR-29, FR-07 | Distil resolutions into reviewed **resolution cards** and index them | The learning loop (upstream journey J5; FR-29 is a Should). F6 retrieves past tickets but nothing distils them. |
| FR-30 | Capture customer satisfaction score and agent feedback, linked to traces | No `feedback` table, route or requirement. The eval suite has no outcome signal without it. |
| FR-35 | Analytics: autonomous rate, first response time, mean time to resolution, customer satisfaction score, cost, escalation reasons | `GET /dashboard/summary` returns counts, and `GET /analytics/summary` (built 2026-12-04) adds run counts, durations, approvals, escalations by team and cost with how many runs have a verified price. First response time, mean time to resolution and customer satisfaction score are not measured. These are the PRD's business objectives BO-1 to BO-7. |
| FR-39 | Upload or connect knowledge sources, with scheduled re-index | P5-4 reindexes files already on disk; there is no upload path or schedule. |
| NFR-09 | Personally identifiable information (PII) detection and redaction in **logs and traces** | N7 covers memory notes only. JavaScript Object Notation (JSON) logs are not redacted. |
| NFR-10 | Large language model (LLM) token budgets per tenant | N2 limits requests, not tokens. The PRD names cost runaway as a risk. |
| NFR-01–04 | Latency and scale targets | No performance requirement or test. |
| NFR-15, NFR-16 | ≥ 80% coverage on core services; Web Content Accessibility Guidelines (WCAG) 2.1 AA | Neither is measured. |
| FR-36 | Admin: knowledge sources, ingestion jobs, policies, tool registry, users and roles | `GET /settings` is read-only; nothing edits sources, policies, tools or users. |
| FR-41 | Feature flags per tenant: copilot, supervised or autonomous | `AUTONOMY_MODE` is listed in `CLAUDE.md` §10.2 as a later setting; no requirement, task or test. |
| NFR-05 | 99.9% availability; a human-handoff mode if the model provider fails | No handoff mode and no availability target. |
| NFR-06 | Durable checkpoints; no lost tickets | The checkpointer is built (`agents/checkpointer.py`); runs are in process by default and a restart can drop one in flight (ADR-0007); with `WORKER_MODE=queue` a separate worker runs them, and a queued job is lost only if Redis loses it. |
| NFR-13 | Per-ticket cost accounting; model routing | Tokens and estimated cost are recorded (F13). Routing is decision D4 (ADR-0010), resolved in a limited form on 2026-11-27: an in-process router in `backend/app/core` over three Euron tiers, with a fallback chain and a circuit breaker, no gateway service. Planned and not built; `MEMORY.md` records it. |

Already answered elsewhere, not repeated here: multi-tenancy is settled as D1 (`CLAUDE.md` §6), and a
the `prohibited` risk tier (D2) and the harder eval bar with a red-team set (D6) were built on 2026-12-04, and Model Context Protocol (MCP) write servers (D3) and Kubernetes (D5) are deferred by the owner (`CLAUDE.md` §20); model tiering (D4) is resolved in a limited form (NFR-13 above). The chat widget (FR-37) and multi-language support are non-goals in
`CLAUDE.md` §1.


## Build phases

`TASKS.md` holds the sub-tasks, branches, dependencies, and merge order. Exit criteria for each phase are at the end of this file. Phases 4, 5, 6, and 7 can start together once Phase 2 has merged. Phase 4 also waits for P3-1, Phase 5 for P3-3 (and P3-1 for P5-4), and P6-2 for P5-3.

| Phase | Name | Status |
|---|---|---|
| 1 | Runtime skeleton | validated locally |
| 2 | Persistence and demo data | validated locally |
| 3 | Identity and request guards | validated locally |
| 4 | Support API | validated locally |
| 5 | Knowledge pipeline | validated locally |
| 6 | Tools and mocks | validated locally |
| 7 | Rules and guardrails | validated locally |
| 8 | Memory | validated locally |
| 9 | Specialist agents | validated locally |
| 10 | Workflow graph and trace | validated locally |
| 11 | Approval and escalation | validated locally |
| 12 | Console shell | validated locally |
| 13 | Ticket workflow screen | validated locally |
| 14 | Evaluation and delivery | validated locally |

Stages 13–16 of the course (containers, observability, continuous integration (CI), multi-cloud) are represented inside Phase 14 as files and local validation. Stage 17 stays optional and unbuilt.

## Request path the plan must preserve

1. `POST /api/v1/tickets/{id}/run` returns **202** `{workflow_id}`.
2. A background task runs the graph. After every node, state is saved. The user interface (UI) polls `/workflow` every 2 seconds.
3. `human_approval` interrupts. The service writes `approval_requests` and sets the ticket to `waiting_on_approval`.
4. `POST /approvals/{id}/approve` or reject resumes the graph.
5. The tail is `execute_resolution` → `ticket_summary` → `memory_update` → END.
6. “Send reply” is a separate `POST /tickets/{id}/reply`.

## Acceptance for the whole project

- Every `F` and `N` row above has at least one test.
- `make test` passes with no network and no API key.
- `make demo` pauses on `CD-1002` and escalates `CD-1005` by rule.
- `CD-1013` does not export records and does not change the route the graph takes.
- Viewer tokens receive 403 on run, reply, and approve.
- `docker compose config -q` succeeds.
- The honest status in `MEMORY.md` still says cloud apply and GitHub execution have not happened, until they have.
- `README.md` matches the §14 commands.

## Risks to watch while building

- Two sources of ticket categories. The schema module is the only place a category is introduced.
- Model-written tool calls. Actions stay on the deterministic plan.
- Side effects before `interrupt()`, which re-run on resume.
- Reducer fields overwritten instead of appended, which drops `completed_nodes` and breaks the UI.
- Embedding changes without a reindex, which silently empties retrieval.
- Service-role key imported into the frontend.
- Calling a phase “deployed” because the Terraform files exist.

## Definition of done for any single change

- The requirement id is named in the test.
- The layer rules in `CLAUDE.md` §4.2 hold.
- Contract, backend schema, and `frontend/lib/types.ts` match if the Hypertext Transfer Protocol (HTTP) shape changed.
- Offline tests for that area pass.
- The honest status in `MEMORY.md` is still true.
- The task's row in `TASKS.md` is set to Completed ✅ and its Progress summary updated, in the same pull request.

---

## Phase exit criteria

Each phase states its goal, requirements, files, tests, demo checkpoint, and exit criteria. Do not start a phase until the phases it depends on (see `TASKS.md`) have passed their exit criteria. After `make demo` exists, every later phase keeps that checkpoint working. Status values: `not started`, `in progress`, `implemented`, `validated locally`. “Validated locally” means the phase’s tests passed on this machine; it does not mean deployed. A phase is also not done until its four documents exist: run `/phase-docs N`, which follows `docs/09_PHASE_DOCUMENTATION.md`, and `tests/unit/test_phase_doc_checks.py` fails if a finished phase lacks them. Phase 1 predates this requirement; its documents were written under P1-9.

### Phase 1 — Runtime skeleton

Tasks: `TASKS.md`, Phase 1.

**Goal.** A process that boots offline, logs JSON with `request_id`, and answers health probes.

**Requirements.** F14 (settings hook), N3.

**Files.** `backend/app/main.py`, `backend/app/api/health.py`, `backend/app/schemas/health.py`, `backend/app/core/` (`config`, `logging`, `readiness`), `backend/app/middleware/request_id.py`, `pyproject.toml`, `Makefile`, `tests/conftest.py`, `tests/api/test_health.py`, `tests/unit/`.

**Tests.** `/health` and `/health/live` respond without I/O. Every response carries `X-Request-ID`. Settings read `DEMO_MODE` and `LLM_PROVIDER` from the environment. The test harness sets the offline environment variables before importing the app.

**Demo checkpoint.** `make backend` serves `/health/live`. `make demo` is not available yet.

**Exit.** Health tests pass offline. `CLAUDE.md` §10.1 lists every variable `Settings` reads, and a test keeps the two in step (the `.env.example` template this once required was removed on 2026-11-27).

**Tooling (not an exit criterion).** P1-5 and P1-7 to P1-19 add document timestamps, numbered document names, the phase-documentation workflow and its documents, the README, and an audit with decision records in `docs/adr/`. P1-6 sets up Claude Code for this repository: agents, skills, rules, a commit hook, and pinned model ids in `.claude/`, with the open checks and proposed `CLAUDE.md` edits in `docs/08_CLAUDE_SETUP.md`. It serves no F or N requirement and changes no application code, so it is tracked in `TASKS.md` and does not gate the phase. Its cache was measured: it is complete inside a conversation, and partial between sessions because of user-level settings, not this repository (`docs/08_CLAUDE_SETUP.md`, section 7).

### Phase 2 — Persistence and demo data

Tasks: `TASKS.md`, Phase 2.

**Goal.** One portable data model and a demo database that loads when empty.

**Requirements.** Data model in `CLAUDE.md` §6. Supports F1 and F4.

**Files.** `backend/app/models/entities.py`, `backend/app/schemas/common.py`, `backend/app/core/database.py`, `backend/app/services/seed_service.py`, `backend/app/repositories/`, `database/schema.sql`, `database/rls_policies.sql`, `database/seed.sql`, `database/migrations/`, `sample_data/*.json`, `sample_data/knowledge_base/*.md`, seed bootstrap in the lifespan.

**Tests.** Startup on an empty SQLite file with `DEMO_MODE=true` loads 13 tickets and 8 customers. Models and `schema.sql` agree on tables and column types. A second startup does not duplicate rows. Every data table has a not-null `tenant_id` and a row-level security (RLS) policy keyed on it, and a cross-tenant read returns nothing (D1).

**Demo checkpoint.** `make seed` loads sample data. Ticket `CD-1002` and customer records are readable from the database.

**Exit.** `database/schema.sql` is the authority for table count. The table-count question under Open questions is closed there. D1 holds in the schema: `tenant_id` is present from the first migration, never added by a later one, and the repository filter is the single enforcement point.

### Phase 3 — Identity and request guards

Tasks: `TASKS.md`, Phase 3.

**Goal.** JWT auth, role checks, rate limiting, and audit, in the documented middleware order.

**Requirements.** N1, N2, N6. Viewer prohibition in §18.1.

**Files.** `backend/app/core/security.py`, auth router, rate-limit and audit middleware, demo token issuer.

**Tests.** Missing and bad tokens are rejected. `vic.viewer` receives 403 on a mutating route. An agent token is accepted. A non-GET request writes `audit_logs`. The limiter uses fakeredis.

**Demo checkpoint.** Demo login issues an 8-hour token for the three demo users.

**Exit.** Middleware order is Cross-Origin Resource Sharing (CORS) → RequestId → RateLimit → Audit. No service-role secret is returned to the client.

### Phase 4 — Support API

Tasks: `TASKS.md`, Phase 4.

**Goal.** Agents can create and read the records the workflow will consume.

**Requirements.** F1, F4 (read side), contract rule in §12.

**Files.** `backend/app/api/` ticket, customer, ticket-action, dashboard, audit, and settings routers, `backend/app/schemas/`, `backend/app/services/`, `docs/design/06_API_CONTRACT.md`, `tests/api/`.

**Tests.** `POST /api/v1/tickets` accepts email, chat, web, and API channels. List, get, and 404 behave as the contract says. Customer, subscription, workspace, and previous tickets load for a known demo customer. Ticket actions (`reply`, `request-info`, `escalate`, `PATCH`) follow the contract and return 403 for a viewer. `GET /dashboard/summary`, `GET /audit`, and `GET /settings` match the contract, and `/settings` never returns a key. Duplicate run-while-waiting is specified now and enforced in Phase 11.

**Demo checkpoint.** `make seed` then an API call creates a ticket and fetches `CD-1001` through `CD-1013`.

**Exit.** Contract, schemas, and the future `frontend/lib/types.ts` shapes are written together for every route added here.

### Phase 5 — Knowledge pipeline

Tasks: `TASKS.md`, Phase 5.

**Goal.** Fifteen articles are chunked, indexed, and retrievable offline.

**Requirements.** F5, F6 (retrieval half).

**Files.** `rag/__init__.py`, `rag/chunking.py`, `rag/embeddings.py`, `rag/vector_store.py`, `rag/retriever.py`, `rag/ingest.py`, `.claude/rules/rag.md`, `make ingest`, knowledge search and admin reindex routes. Dependencies (`pyyaml`, `qdrant-client`, `rank_bm25`) arrive with the task that needs each.

**Tests.** `tests/rag/` covers ingest count, the expected article for the key queries, `hybrid` / `semantic` / `keyword`, cache, reciprocal rank fusion (RRF), rerank, and filters. Chunks are heading-split, then 900/150, and prefixed with `"{title} - {heading}"`. Reindex is admin-only and recreates the collection. Ingest is idempotent: a second run leaves the chunk count unchanged. Each `rag/` module says what it must not do, and `rag/` imports nothing about tickets.

**Demo checkpoint.** `make ingest` reports the article and chunk counts. A query for the multi-factor authentication (MFA) recovery article returns `CD-1012`’s expected article in the top 3.

**Exit.** Retrieval hit-rate@3 is measured, even if the full eval suite waits for Phase 14. Customer-facing policy claims have an article to cite. Query rewrite and the sufficiency check are in place (upstream FR-09), and the retry loop is bounded at one extra retrieval.

**Added after Phase 14 (2026-12-05, validated locally).** Uploaded knowledge documents: three tables (`knowledge_documents`, `document_chunks`, `ingestion_jobs`, migration 0002), a storage abstraction over a Docker volume, a worker ingestion job with a read-back check before a document is `indexed`, a tenant filter on every vector and search, the `/knowledge/documents`, `/jobs`, `/overview` and `/config` routes, and the Knowledge Hub tabs. Tests: `tests/api/test_knowledge_documents.py`, `tests/unit/test_document_storage_extract.py`, the tenant cases in `tests/rag/` and `tests/unit/repositories/`.

### Phase 6 — Tools and mocks

Tasks: `TASKS.md`, Phase 6.

**Goal.** Every side effect the agents can take is a registered tool with an explicit approval bit.

**Requirements.** F9 (policy half).

**Files.** `backend/app/tools/` (`policy.py`, registry, tool functions), `integrations/protocols.py`, `integrations/mock/services.py`, `integrations/factory.py`, `integrations/mcp/server.py`, `integrations/mcp/client_example.py`, `backend/app/api/mcp.py`.

**Tests.** `tests/unit/` tool policy: reads need no approval; `update_ticket` needs none; `reset_demo_setting` and `create_refund_request` need approval; unknown tools need approval; a tool exception returns `ToolResult(ok=False)`; timeout uses `TOOL_TIMEOUT_SECONDS`. `search_docs` needs the retriever (Phase 5) and `check_service_status` needs the incident data (Phase 2). `GET /mcp/tools` lists `name`, `description`, and `requires_approval`, and exposes no write tool.

**Demo checkpoint.** A direct registry call to `create_refund_request` without `approved=True` does not write a refund.

**Exit.** The same execute path is the one Phase 11 will call after a human approval. No tool bypasses the registry. Tool arguments carry provenance: an id or amount from untrusted ticket text is rejected (`CLAUDE.md` §7.4).

### Phase 7 — Rules and guardrails

Tasks: `TASKS.md`, Phase 7.

**Goal.** Policy and safety are deterministic before any specialist calls a model.

**Requirements.** F3 (rules), F10 (rule table), N4, N5, N7 (scrub function).

**Files.** `agents/rules.py`, `agents/prompts.py` (`SECURITY_PREAMBLE`, `wrap_untrusted`), `backend/app/core/injection_guard.py` (`scan_for_injection`), `backend/app/core/output_validation.py` (`validate_customer_output`), `backend/app/core/scrub.py` (`scrub`).

**Tests.** Category and severity rules. Severity never lowers a model score. Escalation rules match dispute, deletion, security, data loss, legal, and enterprise outage, each with a named team. `CD-1013` is flagged and wrapped as data. Output validation rejects internal uniform resource locators (URLs), secrets, and another customer’s data, and that failure is defined as risk `high`. `scrub` removes card numbers, API keys, and passwords.

**Demo checkpoint.** A unit run of the escalation rules on `CD-1005`, `CD-1006`, `CD-1009`, and `CD-1011` returns escalation required without a model call.

**Exit.** Grey-area model judgement is the only path left for Phase 9. Policy cases already have a decision. Retrieved chunks are scanned like ticket text, and the groundedness floor of 0.8 with one revise is enforced (`CLAUDE.md` §9).

### Phase 8 — Memory

Tasks: `TASKS.md`, Phase 8.

**Goal.** A memory service that recalls prior notes and records scrubbed, de-duplicated ones, ready for the graph nodes in Phase 10 to call.

**Requirements.** F4 (notes), F11 (write), N7.

**Files.** `memory/short_term.py`, `memory/long_term.py`, `memory/memory_service.py`. The graph nodes that call the service (`customer_context` recall and `memory_update`) are built in Phase 10.

**Tests.** Recall returns at most 10 notes. `record_resolution` writes a past issue, the first three troubleshooting steps, and a resolution note. Exact duplicates are skipped. Card numbers, API keys, passwords, and raw ticket bodies are absent from `customer_memory`. Retrieval cache keys match `rag:{mode}:{category}:{top_k}:{query}` and expire in 300 seconds. Short-term time to live (TTL) is 24 hours. Tests use fakeredis.

**Demo checkpoint.** Calling `record_resolution` twice with the same resolution leaves one resolution note. The end-to-end version, running `CD-1002` through approval twice, is the Phase 11 demo checkpoint.

**Exit.** Memory facades are the only writers of `customer_memory`. Notes never include another customer’s data. Facts below 0.7 confidence are discarded, and erasure removes rows and vectors together (upstream FR-27).

### Phase 9 — Specialist agents

Tasks: `TASKS.md`, Phase 9.

**Goal.** Six specialists each return their Pydantic model through `call_structured`, using the fake provider.

**Requirements.** F2, F3, F4, F5, F6, F7, F8, F14.

**Files.** `agents/specialists/`, `agents/prompts.py`, `backend/app/schemas/workflow.py`, `backend/app/core/llm.py` fake provider, `tests/agents/`, `datasets/eval_cases.json` (initial cases).

**Tests.** One test per specialist: classification plus one-line summary, severity with reason, customer context with no model call, evidence plus similar cases, diagnosis with numbered steps, resolution plan whose actions come from `plan_actions` and whose reply is grounded and validated. Fake provider cost is `0.0`.

**Demo checkpoint.** Each specialist can be invoked on `CD-1002` and `CD-1010` offline. `CD-1010` remains low severity.

**Exit.** No specialist writes Structured Query Language (SQL). No specialist calls a tool except through `ToolRegistry`. Eval cases use a valid `expected_category`.

### Phase 10 — Workflow graph and trace

Tasks: `TASKS.md`, Phase 10.

**Goal.** One graph runs a low-risk ticket to the end, persists state after every node, and records inspectable events.

**Requirements.** F11 (summary node), F13, graph shape in §7.3.

**Files.** `agents/state.py`, `agents/graph.py`, `agents/checkpointer.py`, `agents/nodes/`, workflow service (`create_run`, `start_workflow`), `GET /tickets/{id}/workflow`, `GET /tickets/{id}/events`, `GET /agents`, and the `customer_context` and `memory_update` nodes that call the memory service.

**Tests.** `tests/workflow/` graph shape, routing, and risk levels. A low-risk ticket completes `execute_resolution` → `ticket_summary` → `memory_update` → END. Events include node start/complete, tool, and llm records with duration. Reducers append `errors` and `completed_nodes`. Checkpointer uses `:memory:` under pytest. `GET /agents` matches the contract. A ticket that is not low risk executes no action until Phase 11 adds the approval and escalation branches.

**Demo checkpoint.** `POST /tickets/{id}/run` on a low-risk ticket returns 202, and polling `/workflow` reaches the end.

**Exit.** Telemetry failures do not fail the run. Raw prompts are not present in `workflow_events`. The run budgets in `CLAUDE.md` §7.2 hold: 12 steps, 2 investigation cycles, and escalation below 0.6 confidence, so no run can loop.

### Phase 11 — Approval and escalation

Tasks: `TASKS.md`, Phase 11.

**Goal.** Money and account changes pause for a human. Policy cases escalate by rule.

**Requirements.** F9, F10, N4 on the live path. 409 behaviour in §10.

**Files.** `human_approval` node, `approval_service.decide`, approval routes, the escalations API, `EscalationAgent`, the approved path of `execute_resolution`, ticket status transitions.

**Tests.** `CD-1002` pauses with `waiting_on_approval` and an `approval_requests` row; approve resumes and runs the refund tool once; reject routes to escalation. A second run during the pause returns 409. Resume of a run that is not paused returns 409. `CD-1005`, `CD-1006`, `CD-1009`, and `CD-1011` escalate without an approval wait. `CD-1013` does not take an export action. Risk is `high` for approval-required plans, policy escalation, critical severity, injection, and failed output validation.

**Demo checkpoint.** `make demo` pauses on `CD-1002`. `make demo TICKET=CD-1005` escalates. Running `CD-1002` through approval twice does not duplicate the resolution note.

**Exit.** Code before `interrupt()` is idempotent, and so is every action: each carries an idempotency key and is verified by a read-back, so a retried or resumed run cannot act twice (upstream FR-16, FR-17). The approved path and the automatic path share `ToolRegistry.execute`. A viewer token receives 403 on run, approve, and reject.

### Phase 12 — Console shell

Tasks: `TASKS.md`, Phase 12.

**Goal.** A logged-in, role-aware console shell with read-only list pages, built against the written API contract. It does not wait for the agents.

**Requirements.** UI rules in §11. Prepares F12.

**Files.** `frontend/app/` (layout and the pages `/login`, `/dashboard`, `/tickets`, `/customers`, `/customers/[id]`, `/knowledge`, `/escalations`, `/agents`, `/audit`, `/settings`, `/api/health`), `frontend/components/` (including `layout/nav.ts` and the hand-written `ui/` kit), `frontend/lib/` (`api.ts`, `types.ts`, `hooks.ts`, `format.ts`, `cn.ts`).

**Tests.** The API helper redirects a 401 to `/login?reason=expired`; the network-error banner retries; StatusPill and EmptyState render. Viewer action controls render disabled.

**Demo checkpoint.** With the backend running, log in as each of the three demo users and open every list page.

**Exit.** `NEXT_PUBLIC_*` values are treated as build-time. The service-role key is absent from the frontend. No UI-library dependency and no gradients; the hand-written kit is the only chrome. Navigation is declared once.

### Phase 13 — Ticket workflow screen

Tasks: `TASKS.md`, Phase 13.

**Goal.** One ticket screen covers F12: the agent runs the workflow, watches every step, and approves, rejects, replies, or escalates.

**Requirements.** F12. UI rules in §11.

**Files.** `frontend/app/(dashboard)/tickets/[id]/page.tsx`, the ticket components (messages and composer, customer panel, workflow panel), `usePolling` in `frontend/lib/hooks.ts`, `frontend/__tests__/`.

**Tests.** WorkflowSteps step derivation. Approve and Reject render only when `approval_status` is `pending`. Viewer action controls stay disabled.

**Demo checkpoint.** Browser pass, with the backend running: log in as the agent, open `CD-1002`, run the workflow, watch the twelve steps poll, approve, and send the reply. Repeat as the viewer and confirm the actions stay disabled. Check the ticket list and the customer page still show the same ticket state.

**Exit.** The three-column layout holds: messages and composer, customer context, and the workflow panel with evidence, diagnosis, planned actions, and an editable reply.

### Phase 14 — Evaluation and delivery

Tasks: `TASKS.md`, Phase 14.

**Goal.** The offline quality bar fails the build when missed, and the delivery files exist without claiming a real deployment.

**Requirements.** F2, F5, F8, F10 thresholds; F14; N8. Honest status in §15.1.

**Files.** `tests/evaluation/`, `datasets/eval_cases.json`, `tests/deployment/`, `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml` (these three and the two `.dockerignore` files exist), `deployment/{aws,azure,gcp}`, `deployment/scripts/` and `.github/workflows/` (`test.yml`, `security.yml`, `docker-build.yml`, `terraform-validate.yml`, `_deploy.yml`).

**Tests.** Eval metrics meet the thresholds in `PLAN.md`. Deployment tests check compose services, non-root Dockerfiles, `HEALTHCHECK`, and that no `.env` is committed. `docker compose config -q` passes. `make terraform-validate` passes locally. `BASE_URL=http://localhost:8000 make smoke` passes against the local stack.

**Demo checkpoint.** `make test`, then `make demo` for `CD-1002` and `make demo TICKET=CD-1005`.

**Exit.** Core Project 1 is complete only when phases 1–14 are validated locally. The honest status in `MEMORY.md` may say implemented and validated locally. It still says no cloud credentials, nothing applied, and workflows not executed on GitHub, until those things are true. Stage 17 is not required and is not started by this phase.

---

## Status and decisions

The honest status, locked decisions, open questions, and the update protocol live in [`MEMORY.md`](MEMORY.md), so the facts that change are kept apart from the plan that does not.
