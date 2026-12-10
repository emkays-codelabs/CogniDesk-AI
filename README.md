# CogniDesk AI

_Last updated: 2026-12-10 21:00 +0530_

> **Intelligent Resolution. Human-Controlled Decisions.**
>
> CogniDesk AI is an AI-Powered Customer Support & Ticket Investigation Platform. A ticket arrives,
> a team of AI agents investigates it and proposes a resolution, and a human approves anything that
> costs money or touches an account.

> CogniDesk AI is a product by Saffronyx.in. Think Smarter. Resolve Faster. Designing Intelligent Systems That Last.

**Built by Saffronyx.in — AI Product & Engineering Studio**

Designing Intelligent Systems That Last.

🌐 https://saffronyx.in

**Status**: All 14 phases and all 84 tasks are done and validated locally: the backend, the six-agent LangGraph workflow with human approval, the console and landing page, the evaluation thresholds, and Docker Compose on PostgreSQL (with pgvector) and Redis. The Terraform is validated and never applied. Not done: any cloud deployment, a verified GitHub Actions run, and the items in `CLAUDE.md` section 20. **Version**: 0.1.0

**Name note**: the product, the repository, the Python package, the containers and the demo users are all CogniDesk AI (`cognidesk`).

**Jump to:** [Table of contents](#table-of-contents) · [Getting started](#5-getting-started) · [How the numbering works](#71-how-the-project-numbering-works) · [Glossary](#8-glossary)

## Table of contents

1. [About CogniDesk AI](#1-about-cognidesk-ai)
   - [1.1 What it does](#11-what-it-does)
   - [1.2 How a ticket is handled](#12-how-a-ticket-is-handled)
   - [1.3 The one design rule](#13-the-one-design-rule)
2. [Project status](#2-project-status)
3. [Architecture](#3-architecture)
4. [Roadmap](#4-roadmap)
5. [Getting started](#5-getting-started)
   - [5.1 What you need](#51-what-you-need)
   - [5.2 Install and run](#52-install-and-run)
   - [5.3 Without make](#53-without-make)
   - [5.4 Activate the environment](#54-activate-the-environment)
   - [5.5 Run with containers](#55-run-with-containers)
   - [5.6 Start the whole project with Docker, step by step](#56-start-the-whole-project-with-docker-step-by-step)
   - [5.7 Sign in with email and password](#57-sign-in-with-email-and-password)
6. [Development](#6-development)
   - [6.1 Everyday commands](#61-everyday-commands)
   - [6.2 Working with Claude Code](#62-working-with-claude-code)
   - [6.3 Branches and pull requests](#63-branches-and-pull-requests)
7. [Where to find things](#7-where-to-find-things)
   - [7.1 How the project numbering works](#71-how-the-project-numbering-works)
   - [7.2 Folder structure](#72-folder-structure)
8. [Glossary](#8-glossary)
   - [8.1 Abbreviations](#81-abbreviations)
   - [8.2 Label schemes](#82-label-schemes)
   - [8.3 Plain words](#83-plain-words)
9. [Ownership & Attribution](#9-ownership--attribution)

## 1. About CogniDesk AI

CogniDesk AI is built for support agents, not for customers. It is shown here working for a fictional
software company, also called CogniDesk AI, which sells team collaboration, cloud file storage, billing,
workspaces and application programming interface (API) access.

### 1.1 What it does

- Reads a new support ticket and works out what it is about and how urgent it is.
- Looks up the customer, their plan and their earlier tickets.
- Searches the knowledge base and shows the articles it used, so every claim can be checked.
- Suggests likely causes, step-by-step checks and a draft reply.
- Stops and asks a person before any refund or account change.
- Escalates risky cases, such as security incidents, data loss and payment disputes, to the right team.
- Remembers what it learned for the customer's next ticket.

### 1.2 How a ticket is handled

```mermaid
flowchart LR
    A[Ticket arrives] --> B[Understand and classify]
    B --> C[Investigate and retrieve]
    C --> D[Troubleshoot]
    D --> E[Decide and plan]
    E --> F{Needs a human?}
    F -- yes --> G[Approval or escalation]
    F -- no --> H[Act]
    G --> H
    H --> I[Remember]
```

### 1.3 The one design rule

**Rules decide policy. The model adds judgement.**

Cases such as payment disputes, account deletion, security incidents and data loss are escalated by
fixed, tested rules. They are never left to the model's odds. Anything that involves a refund or an
account change waits for a recorded human approval.

[↑ Back to top](#cognidesk-ai)

## 2. Project status

All 14 phases (84 tasks) are done and validated locally, and more was added afterwards (the last bullet below). The service runs with a fake model and no API key, seeds a demo database and
answers requests. What exists today:

- **Service basics:** health routes (`/health`, `/health/live`, `/health/ready`), an `X-Request-ID` on every
  response and log line, redacted settings and JavaScript Object Notation (JSON) logging.
- **Data:** SQLAlchemy models for 20 tables, tenant-scoped repositories, the Postgres schema, row-level
  security policies and a first migration (the Structured Query Language (SQL) was text-checked at first and, on 2026-11-27, run against a real Postgres 16, where the app now runs in Docker), and demo
  data: 13 tickets and 8 customers.
- **Identity and guards:** JSON Web Token (JWT) sign-in (three demo users, or email and password), role checks, a Redis rate
  limit and an audit log of every non-GET request.
- **Support API:** create, list and read tickets and customers, reply, request information, escalate and update
  a ticket, plus the dashboard summary, audit and settings views.
- **Knowledge:** 15 fictional articles, a chunker, a vector store (PostgreSQL with pgvector; in memory for tests), hybrid
  retrieval (semantic plus BM25) and search and reindex routes. Agents can also upload their own PDF, DOCX, TXT or
  Markdown documents in the Knowledge Hub: they are stored on a Docker volume (Amazon S3 on AWS), extracted, chunked, embedded and
  indexed by the worker, and become searchable only after a read-back check (statuses, retry, reprocess and
  delete included; see `docs/11_USER_GUIDE.md` section 4.5).
- **Tools:** a tool registry with approval, timeout, idempotency and provenance checks, mock integrations
  (nothing real is sent or refunded), read and write tools, and an optional read-only Model Context Protocol (MCP) server (five read tools, access token, server-side tenant, bounded inputs, audit; see `docs/13_MCP_INTEGRATION.md`).
- **Guardrails:** policy rules for escalation and severity, prompt-injection defence, customer-output
  validation and a secret scrubber.
- **Memory:** short-term memory in Redis and long-term customer memory in the database, with duplicate
  skipping, a confidence floor and erasure.
- **Console:** a Next.js app with navigation, a small user interface (UI) kit and its pages, including the ticket screen with its workflow steps,
  evidence, approvals and actions, an analytics page and a tools-and-policies page. The headed browser test (7 cases) passed against the Docker stack
  on 2026-12-08.
- **Containers:** Dockerfiles for the backend and frontend and a Compose stack of five services (frontend, backend, worker, Postgres with pgvector
  and Redis; Qdrant was replaced by pgvector on 2026-12-08). The stack was built and run with the real Euron model on 2026-11-27, and again on 2026-12-05 with the worker (see `MEMORY.md`).
- A test suite with no outside network and no API key (it needs a local PostgreSQL and Redis in Docker), a linter (Ruff) and a `Makefile`.
- Tests that keep the documents honest: the task tracker's counters and dependencies, every link, the roadmap in this
  file, and the decision records are all checked, so a document that drifts fails the build.
- A Claude Code setup in `.claude/` (see [6.2](#62-working-with-claude-code)).
- The written specification and plan (see [7](#7-where-to-find-things)).
- Architecture decision records in `docs/adr/`: fourteen decisions recorded. Two were built on 2026-12-04 (the prohibited tool tier and the harder evaluation bar) and two are deferred (write-capable MCP and Kubernetes).
- The system diagrams and the API contract in `docs/`. The routes in the contract are built.

- **Language-model layer and agents (Phase 9):** a `get_llm()` factory with a deterministic fake provider and an
  OpenAI-compatible provider (`openai`, or `euron`, Euron's euri API), `call_structured`, the six specialist agents and a
  16-case evaluation dataset. The LangGraph workflow (Phase 10), approvals and escalations (Phase 11), the console and ticket screen (Phases 12 and 13) and the evaluation and delivery files (Phase 14) are built on top.

- **Added after the 14 phases (2026-12-04 and 2026-12-05):** an approval timeout (an undecided approval expires after `APPROVAL_TIMEOUT_MINUTES` and the
  run escalates), memory erasure for an admin (`DELETE /customers/{id}/memory` and an Erase memory button), a tenant setting on every Postgres
  transaction (checked on a real Postgres as a non-superuser), a separate workflow worker (`WORKER_MODE=queue`), a prohibited tool tier that no approval can
  unlock, a red-team set of 12 hostile tickets (none succeed) with a harder evaluation bar, and the analytics and tools-and-policies pages.

Nothing is deployed. Not built or not run: a real cloud deployment (the Terraform is validated, never applied), a green GitHub Actions run for the current code,
self-registration and password reset, write-capable MCP and Kubernetes (deferred),
and the model's quality at scale (the evaluation sets are small). `MEMORY.md` lists every open item.

[↑ Back to top](#cognidesk-ai)

## 3. Architecture

| Layer | Choice |
|---|---|
| Frontend | Next.js 15 (App Router), TypeScript, Tailwind |
| Backend | FastAPI, Pydantic v2, async SQLAlchemy 2 |
| Orchestration | LangGraph workflow coordinating six specialist agents |
| Retrieval | Hybrid semantic and keyword search with reranking and cited evidence |
| Data | PostgreSQL (data, vectors with pgvector, workflow state) and Redis, both running in Docker |
| Safety | Prompt-injection defence, output checks, role-based access, audit log |
| Delivery | Docker Compose, GitHub Actions, Terraform (AWS is the target; nothing is deployed) |

The six agents are the Support Supervisor, Customer, Knowledge, Troubleshooting, Resolution and Escalation
agents.

The whole stack is designed to run with a fake language model, so the tests and the demo need no
API key. The real model is Euron's OpenAI-compatible euri API, reached through a small router
inside the backend rather than a separate gateway service.

[↑ Back to top](#cognidesk-ai)

## 4. Roadmap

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

All 14 phases are built and checked locally (84 of 84 tasks). The task list is in `TASKS.md`.

[↑ Back to top](#cognidesk-ai)

## 5. Getting started

### 5.1 What you need

[uv](https://docs.astral.sh/uv/). It installs Python 3.12 if you do not have it.

### 5.2 Install and run

```bash
make setup              # install packages and set the git hooks path (copy .env.example to .env, see below)
make backend            # start the API on http://localhost:8000 (reloads when you edit)
curl http://localhost:8000/health/ready
```

On Windows, `make` is not included. Install it with `winget install ezwinports.make`.

### 5.3 Without make

```bash
uv sync
uv run uvicorn app.main:app --app-dir backend --reload --port 8000
```

### 5.4 Activate the environment

You can activate the virtual environment instead of typing `uv run` before each command:

```bash
# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

Copy the placeholders-only template and add your own key: `cp .env.example .env` (PowerShell: `Copy-Item .env.example .env`). `.env` is ignored by git; `.env.example` is committed and holds no secret. The variables are listed in section 10.1 of `CLAUDE.md`, the template holds only the ones you may need to change, and a test keeps that list and `Settings` in step. The only value you must supply is `LLM_API_KEY` (Euron); also set a long random `JWT_SECRET`. The tests need no `.env` at all. Never commit real keys.

### 5.5 Run with containers

With Docker running, from the repository root:

```bash
docker compose up --build
```

The stack is `frontend` (:3000), `backend` (:8000), a `worker` that runs the workflows the backend queues in Redis (`WORKER_MODE=queue`), `postgres` (with pgvector, holding data, vectors and workflow checkpoints) and `redis`, with named volumes. The chat model and the embeddings are Euron, chosen in `.env` (`LLM_PROVIDER=euron`, `EMBEDDING_PROVIDER=euron`). On start the backend creates its tables, seeds the demo data and indexes the knowledge base when it is empty. Row-level security is enforced for application sessions (migration `0002`, role `cognidesk_rls`); the repository filter remains as the first boundary. The vector table and the checkpoint tables have no policy. The stack last ran on 2026-12-08 (see `MEMORY.md`). Compose values win over `.env` for the keys it sets.

Check a running stack with `BASE_URL=http://localhost:8000 make smoke`, and drive it in a visible browser with `cd frontend && npm run e2e` (Playwright). `make terraform-validate` checks the AWS Terraform offline; nothing is applied.

If a host port is busy, move it. `BACKEND_PORT` (default 8000) and `FRONTEND_PORT` (default 3000) set the host side of each mapping, the browser-facing API uniform resource locator (URL) and the allowed Cross-Origin Resource Sharing (CORS) origin:

```bash
BACKEND_PORT=18000 FRONTEND_PORT=13000 docker compose up --build
```

These two are compose-only variables, so they are not in the `CLAUDE.md` variable list and `Settings` does not read them. The frontend image inlines the API port at build time, so rebuild it after changing `BACKEND_PORT`.

### 5.6 Start the whole project with Docker, step by step

This starts the backend, the worker, the frontend and the two data services (PostgreSQL with pgvector, and Redis). Run every command from the repository root, in PowerShell or a terminal.

1. **Install Docker Desktop** and start it. Check with `docker --version` and `docker compose version`.
2. **Create your `.env`** (never commit it): `Copy-Item .env.example .env` in PowerShell, or `cp .env.example .env`. Open it and set `LLM_API_KEY` (your Euron key), a long random `JWT_SECRET`, and the four model lines (`LLM_MODEL`, `LLM_MODEL_FAST`, `LLM_MODEL_SMART`, `LLM_MODEL_REASONING`). To run with no key at all, set `LLM_PROVIDER=fake`, `EMBEDDING_PROVIDER=fake` and `EMBEDDING_DIMENSIONS=384`.
3. **Validate the file:** `docker compose config -q` prints nothing when it is valid.
4. **Start the data services first** (optional, shows they are healthy before the app starts): `docker compose up -d postgres redis`, then `docker compose ps`.
5. **Build and start the backend and the worker:** `docker compose up -d --build backend worker`. The backend creates its tables, seeds the demo data and indexes the built-in articles. Wait until `docker compose ps` shows `backend` as `healthy`, or check `curl http://localhost:8000/health/ready` (it should report `ready`). The API documentation is at http://localhost:8000/docs.
6. **Build and start the frontend:** `docker compose up -d --build frontend`, then open http://localhost:3000.
7. **Sign in** with one of the demo users on the login page: `admin@cognidesk.demo` (everything), `sam.agent@cognidesk.demo` (runs, approves, replies, uploads) or `vic.viewer@cognidesk.demo` (read only).
8. **Try it:** open Tickets, pick CD-1002 and run the AI workflow; open Knowledge, Documents and upload a PDF, DOCX, TXT or Markdown file, and wait for the status `indexed`.

Or start everything at once: `docker compose up -d --build`.

Everyday commands:

| Task | Command |
|---|---|
| See what is running | `docker compose ps` |
| Follow the backend log | `docker compose logs -f backend` |
| Follow the worker log (ingestion and workflow jobs) | `docker compose logs -f worker` |
| Follow the frontend log | `docker compose logs -f frontend` |
| Rebuild after changing backend code | `docker compose up -d --build backend worker` |
| Rebuild after changing frontend code | `docker compose up -d --build frontend` |
| Restart one service | `docker compose restart backend` |
| Stop everything (data is kept in volumes) | `docker compose down` |
| Stop and erase all data, including uploaded documents | `docker compose down -v` |

If a port is busy, set `BACKEND_PORT` and `FRONTEND_PORT` (section 5.5). If the backend is not healthy, read `docker compose logs backend`. Leave `DATABASE_URL` out of `.env` to use the local database; if you set it, it must start with `postgresql+asyncpg://`. A wrong `LLM_API_KEY` or an embedding size that differs from the existing vectors are the usual causes (after changing the embedding model, reindex the knowledge base, or use `docker compose down -v` once, which deletes the local data). Uploaded originals live on the `backend-data` volume at `/app/data/documents`.

Without Docker: run `make backend` for the API (section 5.2) and `cd frontend && npm install && npm run dev` for the console on http://localhost:3000; the API then needs a reachable PostgreSQL (`DATABASE_URL`) and Redis (`REDIS_URL`), and uses the offline fake model unless `.env` says otherwise.

### 5.7 Sign in with email and password

By default you pick a demo user. For real sign-in, an administrator creates each account (the command asks for a password of at least 12 characters):

```bash
docker compose exec backend python -m app.services.user_admin you@example.com admin "Your Name"
```

The sign-in page then shows an email and password form. Set `DEMO_MODE=false` to remove the demo buttons. There is no self-registration or password reset; run the same command again to set a new password.

[↑ Back to top](#cognidesk-ai)

## 6. Development

### 6.1 Everyday commands

```bash
make test               # start the test PostgreSQL and Redis, then run the tests (no API key)
make lint               # check the code with ruff (or: uv run python -m ruff check .)
make format             # format the code with ruff
make seed               # load the demo data into the database
make migration m="add x" # after changing a model: write an Alembic migration, then review it
make migrate            # apply migrations by hand (the backend also does it at startup)
make ingest             # chunk and index the knowledge base
make mcp                # start the read-only MCP server (needs MCP_ACCESS_TOKEN from scripts/mcp_token.py)
cd frontend && npm run dev | npm run lint | npm run test -- --run | npm run build
```

Also available: `make demo`, `make smoke` and `make terraform-validate`.

On some Windows machines `uv run pytest` fails with a "trampoline" path error. `uv run python -m pytest` works.

### 6.2 Working with Claude Code

The shared part of `.claude/` is committed, so a clone gets the same setup. Sonnet is the default model. Opus is
used only for planning and for single design questions, and Haiku for searching and reading long logs. This
keeps routine work cheap.

| Command | What it does |
|---|---|
| `/plan P2-1` | Writes a plan for a task from `TASKS.md` to `.claude/plans/` (not committed) |
| `/implement <plan file>` | Carries out an approved plan, tests first |
| `/test`, `/review` | Runs targeted tests and gives a short digest; reviews the current changes |
| `/phase-docs 1` | Writes a finished phase's four documents |
| `/pr-review 10`, `/consult-opus`, `/cost-report` | Reviews a pull request; asks one design question; shows cost and cache health |

A hook runs `ruff`, `pytest` and, when `frontend/node_modules` exists, the frontend lint and tests before Claude makes a commit, and blocks it if any fails. It
does not run when you commit by hand. Setup notes and open checks are in
[`docs/08_CLAUDE_SETUP.md`](docs/08_CLAUDE_SETUP.md).

Personal settings stay out of the repository: put overrides for `CLAUDE.md` in `CLAUDE.local.md` and per-machine
settings in `.claude/settings.local.json`. Git ignores both.

### 6.3 Branches and pull requests

One task is one branch and one pull request. Name the branch as in `TASKS.md`: `feature/<name>` for product work,
`docs/<name>` for documents and `chore/<name>` for tooling. The repository has a single branch, `main` (owner decision, 2026-12-05): commit and push to it, with no `development` or `testing` branch. Each change
also updates `TASKS.md`. The full flow is in [`docs/07_GIT_WORKFLOW.md`](docs/07_GIT_WORKFLOW.md).

[↑ Back to top](#cognidesk-ai)

## 7. Where to find things

| You want | Open |
|---|---|
| The full specification and coding rules | `CLAUDE.md` |
| Requirements and what each phase must achieve | `PLAN.md` |
| Every task, its branch and its status | `TASKS.md` |
| Honest status, decisions and open questions | `MEMORY.md` |
| The business case, product, high-level and low-level design | `docs/01` to `docs/04` |
| How to use the console, from sign-in to resolution | [`docs/11_USER_GUIDE.md`](docs/11_USER_GUIDE.md) |
| Git and GitHub flow | `docs/07_GIT_WORKFLOW.md` |
| Every abbreviation written out | [`docs/12_GLOSSARY.md`](docs/12_GLOSSARY.md) |
| The optional read-only MCP server and Claude Desktop setup | [`docs/13_MCP_INTEGRATION.md`](docs/13_MCP_INTEGRATION.md) |
| The system diagrams and the API contract | `docs/05_ARCHITECTURE.md`, `docs/06_API_CONTRACT.md` |
| Why an architecture choice was made | `docs/adr/` |
| Documents written for each finished phase (local only, not in git) | `internal/` |

The upstream design documents, `docs/01` to `docs/04`, describe the full multi-tenant product. This repository
builds a single-tenant first version of the same architecture, and `docs/05_ARCHITECTURE.md` shows that version.
`CLAUDE.md` section 1.1 lists the differences.

### 7.1 How the project numbering works

Every requirement, decision, task and demo ticket carries a short label, and each label family has one home. Read the diagram left to
right: requirements say what the product must do, decisions say why it is built this way, phases and tasks say how it was delivered, and the
demo data exercises it. For example, `P10-5` is task 5 of phase 10 in `TASKS.md`, and it implements the requirements it names (such as `F9`).
The full list of labels is in [8.2 Label schemes](#82-label-schemes).

```mermaid
flowchart LR
    subgraph REQ["What must it do"]
        direction TB
        BO["BO-1 to BO-7<br/>business objectives"]
        FR["FR-01 to FR-42<br/>NFR-01 to NFR-16<br/>upstream requirements"]
        F["F1 to F14<br/>N1 to N8<br/>this project's requirements"]
        BO --> FR --> F
    end

    subgraph DEC["Why it is built this way"]
        direction TB
        D["D1 to D6<br/>design decisions"]
        ADR["ADR-0001 to ADR-0012<br/>one record per decision"]
        D --> ADR
    end

    subgraph DEL["How it was delivered"]
        direction TB
        PH["Phase 1 to Phase 14<br/>14 build phases"]
        PT["P10-5<br/>phase 10, task 5"]
        BR["one branch, one commit,<br/>one test per task"]
        PH --> PT --> BR
    end

    subgraph DATA["What it runs on"]
        direction TB
        CD["CD-1001 to CD-1013<br/>13 demo tickets"]
        J["J1 to J5<br/>user journeys"]
    end

    F -->|"each maps to at least one"| TEST["tests/"]
    PT -->|"implements"| F
    D -.->|"changes"| F
    CD -->|"exercise"| F
    J -.->|"shape"| FR
```

[↑ Back to top](#cognidesk-ai)

### 7.2 Folder structure

```text
87_CloudDesk/
├── backend/             FastAPI service
│   ├── Dockerfile
│   └── app/
│       ├── main.py      application start-up
│       ├── worker.py    runs queued workflow and ingestion jobs
│       ├── api/         HTTP routes, one file per area (tickets, approvals, knowledge, ...)
│       ├── core/        settings, database, Redis, security, model router, guardrails, logging
│       ├── middleware/  request id, rate limit, audit
│       ├── models/      SQLAlchemy tables
│       ├── schemas/     request and response shapes
│       ├── repositories/ all database queries, filtered by tenant
│       ├── services/    business steps that join repositories and the graph
│       └── tools/       tool registry, approval policy, read and write tools
├── agents/              LangGraph workflow: state, graph, checkpointer, rules, prompts,
│                        nodes/ (graph steps), specialists/ (six agents)
├── rag/                 text extraction, chunking, embeddings, vector store, hybrid search
├── memory/              short-term (Redis) and long-term (database) customer memory
├── integrations/        interfaces, mock/ services, mcp/ read-only MCP server
├── frontend/            Next.js console: app/ pages, components/, lib/ (API client, types),
│                        __tests__/ unit tests, e2e/ browser test, public/ images
├── database/            alembic/ migrations, schema.sql, rls_policies.sql, seed.sql
├── sample_data/         demo tickets, customers and other records, knowledge_base/ articles
├── datasets/            evaluation and red-team cases
├── tests/               unit/, api/, rag/, agents/, workflow/, evaluation/, integrations/, deployment/
├── scripts/             demo, test services, MCP token, document stamping and checks
├── deployment/          Terraform (aws/), environments/ variable files, scripts/
├── docs/                numbered documents 01 to 13 and adr/ (decision records)
├── internal/            per-phase documents, local only (git-ignored)
├── .claude/             Claude Code setup: agents/, skills/, rules/, hooks/, plans/
├── .github/workflows/   test, security, image build, Terraform check, deploy
├── .githooks/           pre-commit hook
├── CLAUDE.md            specification and coding rules
├── PLAN.md              requirements and phase goals
├── TASKS.md             every task and its status
├── MEMORY.md            honest status and decisions
├── Makefile             common commands
├── docker-compose.yml   the local stack
├── docker-compose.test.yml  throwaway PostgreSQL and Redis for tests
├── pyproject.toml       Python packages and tool settings (uv.lock pins them)
└── .env.example         settings template; copy it to .env, which is never committed
```

[↑ Back to top](#cognidesk-ai)

## 8. Glossary

Every abbreviation used in this repository's documents, written out. The documents themselves write an abbreviation in full the first time it appears in a file, with the abbreviation in brackets; this list is the one place to look one up. Code, file names, HTTP methods and product names (for example Next.js, LangGraph, pgvector) are not abbreviations and are not listed. The same list is in [`docs/12_GLOSSARY.md`](docs/12_GLOSSARY.md).

### 8.1 Abbreviations

| Abbreviation | Meaning |
|---|---|
| ACM | AWS Certificate Manager |
| ACR | Azure Container Registry |
| ACSRP | Autonomous Customer Support and Resolution Platform |
| ADR | Architecture decision record |
| AI | Artificial intelligence |
| AKS | Azure Kubernetes Service |
| ALB | Application Load Balancer |
| API | Application programming interface |
| ASGI | Asynchronous Server Gateway Interface |
| AWS | Amazon Web Services |
| BO | Business objective |
| BRD | Business requirements document |
| CDN | Content delivery network |
| CI | Continuous integration |
| CLI | Command-line interface |
| CMEK | Customer-managed encryption keys |
| CORS | Cross-Origin Resource Sharing |
| CPU | Central processing unit |
| CRM | Customer relationship management |
| CRUD | Create, read, update and delete |
| CSAT | Customer satisfaction score |
| CSI | Container Storage Interface |
| CSP | Content Security Policy |
| CSRF | Cross-site request forgery |
| CSS | Cascading Style Sheets |
| CSV | Comma-separated values |
| DB | Database |
| DDL | Data definition language |
| DLQ | Dead-letter queue |
| DNS | Domain Name System |
| DOM | Document Object Model |
| DR | Disaster recovery |
| DRY | Don't repeat yourself |
| E2E | End-to-end |
| ECR | Elastic Container Registry |
| ECS | Elastic Container Service |
| EKS | Elastic Kubernetes Service |
| ETL | Extract, transform and load |
| FAQ | Frequently asked questions |
| FR | Functional requirement |
| FRT | First response time |
| FS | File system |
| GCP | Google Cloud Platform |
| GCS | Google Cloud Storage |
| GDPR | General Data Protection Regulation |
| GKE | Google Kubernetes Engine |
| HA | High availability |
| HITL | Human in the loop |
| HLD | High-level design |
| HMAC | Hash-based message authentication code |
| HPA | Horizontal Pod Autoscaler |
| HS256 | HMAC with SHA-256 |
| HTML | Hypertext Markup Language |
| HTTP | Hypertext Transfer Protocol |
| HTTPS | Hypertext Transfer Protocol Secure |
| IaC | Infrastructure as code |
| IAM | Identity and access management |
| ID | Identifier |
| IDE | Integrated development environment |
| INR | Indian rupees |
| IP | Internet Protocol |
| IRSA | IAM Roles for Service Accounts |
| JSON | JavaScript Object Notation |
| JSONB | JSON binary |
| JWKS | JSON Web Key Set |
| JWT | JSON Web Token |
| KB | Knowledge base |
| KEDA | Kubernetes Event-driven Autoscaling |
| KMS | Key Management Service |
| KPI | Key performance indicator |
| LB | Load balancer |
| LLD | Low-level design |
| LLM | Large language model |
| MCP | Model Context Protocol |
| MFA | Multi-factor authentication |
| MIME | Multipurpose Internet Mail Extensions |
| ML | Machine learning |
| MRR | Mean reciprocal rank |
| MTTR | Mean time to resolution |
| MVP | Minimum viable product |
| NAT | Network address translation |
| NFR | Non-functional requirement |
| NLP | Natural language processing |
| OAuth | Open Authorization |
| OCR | Optical character recognition |
| OIDC | OpenID Connect |
| ORM | Object-relational mapper |
| OS | Operating system |
| OTP | One-time password |
| OWASP | Open Worldwide Application Security Project |
| P95 | 95th percentile |
| PDF | Portable Document Format |
| PID | Process identifier |
| PII | Personally identifiable information |
| PITR | Point-in-time recovery |
| PKCE | Proof Key for Code Exchange |
| PR | Pull request |
| PRD | Product requirements document |
| QA | Quality assurance |
| RAG | Retrieval-augmented generation |
| RAM | Random-access memory |
| RBAC | Role-based access control |
| RCA | Root cause analysis |
| RDS | Relational Database Service |
| REST | Representational State Transfer |
| RFC | Request for Comments |
| RLS | Row-level security |
| RPO | Recovery point objective |
| RPS | Requests per second |
| RRF | Reciprocal rank fusion |
| RS256 | RSA signature with SHA-256 |
| RTO | Recovery time objective |
| S3 | Simple Storage Service |
| SaaS | Software as a service |
| SAML | Security Assertion Markup Language |
| SBOM | Software bill of materials |
| SDK | Software development kit |
| SES | Simple Email Service |
| SHA | Secure Hash Algorithm |
| SLA | Service level agreement |
| SLO | Service level objective |
| SMTP | Simple Mail Transfer Protocol |
| SOC | System and Organization Controls |
| SPA | Single-page application |
| SQL | Structured Query Language |
| SQS | Simple Queue Service |
| SRE | Site reliability engineering |
| SSE | Server-sent events |
| SSH | Secure Shell |
| SSL | Secure Sockets Layer |
| SSO | Single sign-on |
| SVG | Scalable Vector Graphics |
| TCP | Transmission Control Protocol |
| TDD | Test-driven development |
| TLS | Transport Layer Security |
| TTL | Time to live |
| UI | User interface |
| URL | Uniform resource locator |
| USD | United States dollars |
| UTC | Coordinated Universal Time |
| UUID | Universally unique identifier |
| UX | User experience |
| VPC | Virtual private cloud |
| WAF | Web application firewall |
| WCAG | Web Content Accessibility Guidelines |
| WS | WebSocket |
| YAML | YAML Ain't Markup Language |

[↑ Back to top](#cognidesk-ai) · [Glossary](#8-glossary)

### 8.2 Label schemes

| Label | Meaning |
|---|---|
| F1 to F14 | Functional requirement of this project (`CLAUDE.md` section 3) |
| N1 to N8 | Non-functional requirement of this project (`CLAUDE.md` section 3) |
| FR-01 to FR-42 | Functional requirement in the upstream product requirements document |
| NFR-01 to NFR-16 | Non-functional requirement in the upstream product requirements document |
| BO-1 to BO-7 | Business objective in the upstream business requirements document |
| D1 to D6 | Open or settled design decision (`CLAUDE.md` section 20 and `docs/adr/`) |
| P1-1 to P14-5 | Phase number and task number in `TASKS.md` (phase, then task within the phase) |
| CD-1001 to CD-1013 | The 13 demo tickets in `sample_data/tickets.json` |
| J1 to J5 | User journey in the upstream product requirements document |
| ADR-0001 to ADR-0012 | Architecture decision record number in `docs/adr/` |

[↑ Back to top](#cognidesk-ai) · [Glossary](#8-glossary)

### 8.3 Plain words

The documents write "for example" rather than "e.g.", "that is" rather than "i.e.", "versus" rather than "vs", "repository" rather than "repo", "configuration" rather than "config", "environment" rather than "env", "specification" rather than "spec" and "infrastructure" rather than "infra". Environment names such as `dev`, `staging` and `prod` are literal names in file paths and variable files, so they stay as written.

[↑ Back to top](#cognidesk-ai)

## 9. Ownership & Attribution

This project is developed and maintained by **Saffronyx.in**.

**Founder:** Mahesh Kumar  
**Organization:** Saffronyx.in — AI Product & Engineering Studio  
**Website:** https://saffronyx.in

© 2026 Saffronyx.in. All rights reserved.

[↑ Back to top](#cognidesk-ai)
