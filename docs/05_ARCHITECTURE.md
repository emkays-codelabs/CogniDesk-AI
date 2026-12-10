# CogniDesk AI architecture

_Last updated: 2026-12-10 23:37 +0530_

Target architecture for the autonomous support-resolution platform. `CLAUDE.md` wins if this document disagrees with it.

These are CogniDesk AI's own diagrams, written in Mermaid, for the single-tenant v1 this repository builds. The upstream
high-level and low-level designs for the full product are [`03_HLD.md`](03_HLD.md) and [`04_LLD.md`](04_LLD.md) beside this file;
`CLAUDE.md` §1.1 tables where the two differ and §20 lists the decisions still open.

This is the design, and v1 of it is built: all 14 phases exist and run locally in Docker on real services (PostgreSQL, Redis, pgvector for the vectors, Euron embeddings and chat). What is not built: row-level security enforced on the Docker stack (the per-transaction tenant setting is built and was checked on a real Postgres as a non-superuser, but the stack's backend connects as the superuser), and the decisions D3 and D5 in `CLAUDE.md` §20, which the owner deferred. Built after the first release of this design: the approval timeout, the prohibited tool tier, the red-team set and a separate workflow worker. The Terraform and the GitHub workflows are written and validated only: no cloud account has been applied, no workflow has run, and nothing in these diagrams is deployed.

The product is used by support agents of the fictional software as a service (SaaS) **CogniDesk AI**. A ticket is understood, classified, investigated, and turned into a resolution plan. A human approves anything that spends money or changes an account. v1 integrations are mocks: the platform does not send real email and does not issue real refunds.

## 1. System context

Three roles share one console. The browser talks only to Next.js. Next.js calls FastAPI. FastAPI owns the workflow. Data stores and the model sit behind the backend.

| Actor | Enters through | May do |
|---|---|---|
| Viewer | Console | Read tickets, customers, knowledge, and audit |
| Agent | Console | Run a workflow, reply, request information, approve or reject, escalate |
| Admin | Console | Reindex knowledge. Settings are read-only in v1 |

Role rank is `viewer 1 < agent 2 < admin 3`, enforced by `require_role`. Demo users are `admin@cognidesk.demo`, `sam.agent@cognidesk.demo`, and `vic.viewer@cognidesk.demo`.

```mermaid
flowchart TB
    subgraph people["People"]
        direction LR
        Viewer(["Viewer<br/>read"])
        Agent(["Agent<br/>run, approve, reply"])
        Admin(["Admin<br/>reindex"])
    end
    Console["Next.js 15 console<br/>:3000"]
    subgraph platform["FastAPI :8000"]
        direction TB
        Edge["JWT · rate limit · audit · request id"]
        Workflow["LangGraph workflow"]
        Edge --> Workflow
    end
    subgraph stores["Data stores"]
        direction LR
        SQL[("PostgreSQL<br/>data, checkpoints")]
        Vectors[("pgvector<br/>knowledge")]
        Cache[("Redis<br/>queue, limit, cache")]
    end
    subgraph outside["External"]
        direction LR
        Model["LLM provider<br/>Euron or fake"]
        Smith["LangSmith<br/>optional"]
    end
    people --> Console
    Console -->|"REST /api/v1"| Edge
    Workflow --> stores
    Workflow -->|"call_structured"| Model
    Workflow -.-> Smith
```

---

## 2. Component architecture

The workflow is one component inside a normal web application. Hypertext Transfer Protocol (HTTP), Structured Query Language (SQL), prompts, retrieval, and tools stay in separate folders.

| Layer | Folder | Does | Must not |
|---|---|---|---|
| Frontend | `frontend/` | Pages, polling, typed client | Hold any server secret |
| Application programming interface (API) | `backend/app/api/` | HTTP, validation, auth, role-based access control (RBAC), background tasks | Contain business rules |
| Services | `backend/app/services/` | Orchestrate repositories and the graph | Talk HTTP |
| Repositories | `backend/app/repositories/` | SQL through SQLAlchemy | Call a model |
| Core | `backend/app/core/` | Config, large language model (LLM) factory, security, logging, Redis, guardrails, database | Import `agents/` |
| Tools | `backend/app/tools/` | `@tool` functions, `ToolPolicy`, `ToolRegistry` | Bypass the registry |
| Agents | `agents/` | State, graph, nodes, specialists, rules, prompts | Write SQL |
| Retrieval-augmented generation (RAG) | `rag/` | Chunk, embed, retrieve, ingest | Know about tickets |
| Memory | `memory/` | Short-term and long-term facades | Store secrets |
| Integrations | `integrations/` | Protocols, mock adapters, Model Context Protocol (MCP) server | Be imported by `core` |

### 2.1 Frontend

Next.js 15 App Router. The backend is reached only through `frontend/lib/api.ts`. The bearer token lives in `localStorage`. A 401 sends the user to `/login?reason=expired`. The ticket screen polls `/workflow` every 2 seconds.

Pages: `/login`, `/dashboard`, `/analytics`, `/policies`, `/approvals`, `/tickets`, `/tickets/[id]`, `/customers`, `/customers/[id]`, `/knowledge`, `/escalations`, `/agents`, `/audit`, `/settings`, `/api/health`.

The ticket screen is three columns: messages and composer, customer context, and the workflow panel. The workflow panel shows the twelve graph steps, evidence, diagnosis, planned actions, and an editable reply. Viewer action buttons stay disabled. Approve and Reject render only when `approval_status` is `pending`.

### 2.2 Backend edge

Middleware order, outermost first: Cross-Origin Resource Sharing (CORS), then RequestId, then RateLimit, then Audit. (`create_app()` adds them in the reverse order, Audit first, because the last one added is the outermost.)

| Concern | Behaviour |
|---|---|
| N1 JSON Web Token (JWT) | Hash-based message authentication code (HMAC) with SHA-256 (HS256). Sign-in is a demo user or an email and password (scrypt). Demo tokens last 8 hours |
| N2 Rate limit | Fixed window in Redis. Demo ceiling is 120 requests per minute |
| N3 Request id | `X-Request-ID` on every response |
| N6 Audit | One `audit_logs` row for every non-GET request |

Health routes are unprefixed: `/health`, `/health/live` (no I/O, used by probes), `/health/ready` (database, Redis, vector store, LLM).

### 2.3 Specialists

Every specialist returns a Pydantic model. Every model call goes through `call_structured`. Policy is decided in `agents/rules.py` before the model is trusted.

| Agent | Node | Produces | Tools |
|---|---|---|---|
| Supervisor | `understand_ticket`, `classify_severity`, `ticket_summary` | Category, summary, severity | None. Rules classify, score severity, and scan for injection |
| Customer | `customer_context` | Customer, subscription, workspace, history, notes | `get_customer`, `get_subscription`, `get_ticket_history`. No model call |
| Knowledge | `knowledge_retrieval` | Cited evidence, similar cases | `search_docs` |
| Troubleshooting | `troubleshooting` | Probable causes and numbered steps | `check_service_status` |
| Resolution | `resolution_planning` | Summary, customer reply, internal notes, actions | Plans `update_ticket`, `create_refund_request`, `reset_demo_setting` |
| Escalation | `risk_check`, `escalation` | Escalation decision and named team | `create_escalation` |

Planned actions come from `ResolutionAgent.plan_actions`. The model does not invent tool calls.

### 2.4 Tools

All execution goes through `ToolRegistry.execute`. Unknown tools require approval. A tool exception becomes `ToolResult(ok=False)` and does not crash the graph. Timeout is `TOOL_TIMEOUT_SECONDS`.

| Tool | Writes | Needs approval |
|---|---|---|
| `get_customer`, `get_subscription`, `get_ticket_history` | No | No |
| `search_docs`, `check_service_status` | No | No |
| `update_ticket` | Tickets | No |
| `reset_demo_setting` | Workspace admin | Yes |
| `create_refund_request` | Billing | Yes. `MAX_REFUND_WITHOUT_APPROVAL` defaults to 0 |
| `create_escalation` | Escalations | No. This is the safe path |

`assess_risk()` returns `high` when the plan needs approval, a policy escalation fired, severity is critical, injection was detected, or output validation failed.

### 2.5 Complete logical diagram

```mermaid
flowchart TB
    Console["Next.js console<br/>lib/api.ts"] -->|"Bearer JWT"| MW["Middleware<br/>CORS · request id · rate limit · audit"]
    MW --> API["API routers"] --> SVC["Services"]
    SVC --> REPO["Repositories"]
    SVC --> GRAPH

    subgraph GRAPH["LangGraph specialists"]
        direction LR
        SUP["Supervisor"] --> CUS["Customer"] --> KNW["Knowledge"] --> TRB["Troubleshooting"] --> RES["Resolution"] --> ESC["Escalation"]
    end
    RULES{{"Policy rules<br/>always win"}} --> GRAPH

    GRAPH --> CAP
    subgraph CAP["Capabilities"]
        direction LR
        TOOLS["ToolRegistry"] --> MOCK["Mock integrations"]
        RAG["Hybrid retriever"]
        MEM["Memory"]
    end
    MCP["MCP server<br/>read-only"] -.-> TOOLS

    REPO --> PG[("PostgreSQL + pgvector")]
    RAG --> PG
    MEM --> PG
    SVC --> REDIS[("Redis")]
    GRAPH -->|"call_structured"| LLM["LLM provider"]
```

### 2.6 Backend internals

```mermaid
flowchart LR
    B["Browser"] --> CORS["CORS"] --> RID["Request id"] --> RL["Rate limit"] --> AUD["Audit"] --> AUTH["JWT + roles"]
    AUTH --> API["api"] --> SVC["services"]
    SVC --> REPO["repositories"]
    SVC --> AG["agents"]
    AG --> TOOLS["tools"] --> INT["integrations"]
    AG --> RAG["rag"]
    AG --> MEM["memory"]
    CORE["core<br/>settings, LLM, guardrails"] -.-> API
```

---

## 3. Workflow

Every ticket follows one path. Rules decide policy cases. The model judges only the grey area.

```text
Understand → Classify → Investigate → Retrieve → Troubleshoot → Decide → Resolve → Act → Escalate → Remember
```

Node order in `agents/graph.py`:

```text
understand_ticket → classify_severity → customer_context → knowledge_retrieval
  → troubleshooting → resolution_planning → risk_check
      ├─ escalation_required → escalation
      ├─ approval pending → human_approval
      │     ├─ approved → execute_resolution
      │     └─ rejected → escalation
      └─ low risk → execute_resolution
  → ticket_summary → memory_update → END
```

`human_approval` calls `interrupt()`. Code before `interrupt()` re-runs on resume, so it stays small and idempotent. The checkpointer stores state under `thread_id`. The checkpointer is `ThreadedPostgresSaver` (`agents/checkpointer.py`) and writes to the application database, so a paused run survives a restart.

A second `POST /run` while the ticket is `waiting_on_approval` returns 409. Resuming a run that is not paused returns 409.

Runs are bounded so none can loop: at most 12 graph steps, 2 investigation cycles and 2 clarifying
questions, and escalation below 0.6 confidence. A run that exhausts a budget escalates. Retrieved
chunks are scanned for instructions like ticket text, and a reply scoring below 0.8 groundedness is
revised once and then escalated (`CLAUDE.md` §7.2, §9).

Rejection of an approval routes to escalation. `create_escalation` does not need a second approval.

```mermaid
flowchart TB
    A["understand_ticket"] --> B["classify_severity"] --> C["customer_context"] --> D["knowledge_retrieval"] --> E["troubleshooting"] --> F["resolution_planning"] --> R{"risk_check"}
    R -->|"policy case"| ESC["escalation"]
    R -->|"needs approval"| H{{"human_approval<br/>pause"}}
    R -->|"low risk"| X["execute_resolution"]
    H -->|"approved"| X
    H -->|"rejected"| ESC
    ESC --> S["ticket_summary"]
    X --> S
    S --> M["memory_update"] --> Z(["END"])

    classDef gate fill:#fff4ce,stroke:#b58900,color:#000
    classDef stop fill:#fde2e1,stroke:#c0392b,color:#000
    class R,H gate
    class ESC stop
```

### 3.1 Run, pause, approve, reply

1. The console calls `POST /api/v1/tickets/{id}/run`.
2. `workflow_service.create_run()` writes `workflow_runs` and returns **202** `{workflow_id}`.
3. `BackgroundTasks` starts the graph. By default (`WORKER_MODE=inprocess`) the workflow runs in the API process. With `WORKER_MODE=queue`, which the Docker stack sets, the API instead pushes a job onto a Redis list and a separate `worker` process runs it; approvals queue a resume job the same way.
4. After every node, state is saved. The console polls `GET /tickets/{id}/workflow` every 2 seconds.
5. `human_approval` interrupts. The service writes `approval_requests` and sets the ticket to `waiting_on_approval`.
6. `POST /approvals/{id}/approve` or reject calls `approval_service.decide()` and resumes with `Command(resume=…)`.
7. The tail is `execute_resolution`, then `ticket_summary`, then `memory_update`, then END.
8. Send reply is a separate call: `POST /tickets/{id}/reply`. The reply has already passed `validate_customer_output`.

```mermaid
sequenceDiagram
    autonumber
    actor Agent
    participant UI as Console
    participant API as FastAPI
    participant W as Worker and graph
    participant DB as PostgreSQL

    Agent->>UI: Run workflow
    UI->>API: POST /tickets/{id}/run
    API->>DB: insert workflow_runs
    API->>W: queue job (Redis)
    API-->>UI: 202 workflow_id

    loop after every node
        W->>DB: save state and events
        UI->>API: GET /workflow every 2 s
    end

    W->>DB: checkpoint, approval_requests, waiting_on_approval
    Agent->>UI: Approve or reject
    UI->>API: POST /approvals/{id}/approve
    API->>W: resume
    W->>DB: execute, summary, memory

    Agent->>UI: Send reply
    UI->>API: POST /tickets/{id}/reply
```

---

## 4. Knowledge and memory

### 4.1 RAG

`sample_data/knowledge_base/*.md` holds 15 articles. Front matter is `title`, `category`, `tags`, `summary`.

Chunk on headings, then 900-character windows with 150-character overlap. Each chunk is prefixed with `"{title} - {heading}"`.

Retrieval is semantic union BM25, then reciprocal rank fusion with `k=60`, then a heuristic rerank, then an optional model rerank, then one hit per article. Modes are `hybrid` (default), `semantic`, and `keyword`.

Offline embeddings are a hashed bag-of-words, 384 dimensions. Changing the embedding model requires admin `POST /knowledge/reindex`, which recreates the collection.

Customer-facing policy claims cite these articles. Evidence carries `id`, `title`, `source` (`kb://slug#section`), `snippet`, `score`, `url` (`/knowledge/<id>`), and `article_id`.

The vector store is selected by `VECTOR_STORE`: `memory` (tests) or `pgvector` (PostgreSQL, exact cosine search, table `knowledge_vectors`). Nothing outside `rag/` knows which one is live.

Uploaded documents (PDF, DOCX, TXT, Markdown) go through `POST /knowledge/documents`: the original is stored behind `DocumentStorage` (a Docker volume locally, S3 on AWS), and the worker extracts, chunks, embeds and indexes it. Every vector carries its tenant and every search filters on it.

```mermaid
flowchart LR
    subgraph ingest["Ingest"]
        direction LR
        SRC["Articles and uploads"] --> CH["Chunk"] --> EM["Embed"] --> VS[("pgvector")]
    end
    subgraph search["Search"]
        direction LR
        Q["Query"] --> SEM["Semantic"]
        Q --> KW["Keyword BM25"]
        SEM --> RRF["Rank fusion"]
        KW --> RRF
        RRF --> RR["Rerank"] --> CUT["Relevance cut-off"] --> EV["Cited evidence"]
    end
    VS --> SEM
```

### 4.2 Memory

| Tier | Store | Holds | Lifetime |
|---|---|---|---|
| Short-term | Redis | Conversation per ticket, workflow state, retrieval cache | 24 hours. Cache entries last 300 seconds |
| Long-term | `customer_memory` | `preference`, `past_issue`, `troubleshooting`, `note` | Permanent, de-duplicated |

`customer_context` recalls up to 10 notes. `memory_update` writes the past issue, the first three troubleshooting steps, and a resolution note. Every note passes `scrub()`. Exact duplicates are skipped.

Never stored: card numbers, API keys, passwords, raw ticket bodies, or anything about another customer. Cache key shape is `rag:{tenant}:{mode}:{category}:{top_k}:{query}`.

---

## 5. Data model

Two forms on purpose. SQLAlchemy models in `backend/app/models/entities.py` use JavaScript Object Notation (JSON) columns and `String(36)` universally unique identifiers (UUIDs) which keeps the models portable. `database/schema.sql` is the Postgres data definition language (DDL). `schema.sql` is the authority for the table list: 20 tables: the 16 below, `tenants`, and `knowledge_documents`, `document_chunks` and `ingestion_jobs` for uploads.

`profiles`, `customers`, `subscriptions`, `workspaces`, `products`, `tickets`, `ticket_messages`, `support_articles`, `incidents`, `workflow_runs`, `workflow_events`, `resolution_actions`, `approval_requests`, `escalations`, `customer_memory`, `audit_logs`.

The workflow itself is data: `workflow_runs.state` is the `WorkflowState` JSON, plus events, approvals, and resolution actions.

Categories, defined first in `backend/app/schemas/common.py`: `login_issue`, `billing`, `api_failure`, `workspace_permissions`, `storage_quota`, `integration`, `feature_request`, `account`, `security`, `other`.

Statuses: `new`, `in_progress`, `waiting_on_customer`, `waiting_on_approval`, `escalated`, `resolved`, `closed`.

Severity: `low`, `medium`, `high`, `critical`. Channels: `email`, `chat`, `web`, `api`.

```mermaid
erDiagram
    customers ||--o{ subscriptions : has
    customers ||--o{ workspaces : owns
    customers ||--o{ tickets : opens
    customers ||--o{ customer_memory : remembers
    tickets ||--o{ ticket_messages : contains
    tickets ||--o{ workflow_runs : runs
    tickets ||--o{ resolution_actions : plans
    tickets ||--o{ approval_requests : gates
    tickets ||--o{ escalations : routes
    workflow_runs ||--o{ workflow_events : records
    knowledge_documents ||--o{ document_chunks : "split into"
    knowledge_documents ||--o{ ingestion_jobs : "processed by"
```

Every data table also carries `tenant_id` (`String(36)`, not null, indexed, and first in every
composite index), and row-level security (RLS) is keyed on it: `USING (tenant_id = current_setting('app.tenant_id')::uuid)`,
with the API issuing `SET LOCAL app.tenant_id` per transaction. One tenant is seeded and v1 builds no
tenant features (decision D1, `CLAUDE.md` §6). Repositories are the only place the filter lives, so
wherever RLS is not enforced (the Docker stack connects as a superuser) that filter is the boundary.

Most relationships above are foreign keys in `backend/app/models/entities.py` and `database/schema.sql`. Four are logical only, with no foreign key: `profiles` to `audit_logs` (the actor is a text field), `products` to `subscriptions`, `incidents` to `tickets`, and `support_articles` to `workflow_events` (evidence is stored inside the event). The backend
connects with its own database credential on the server. The browser receives only the user's token.

---

## 6. Security boundaries

| Boundary | Rule |
|---|---|
| Browser | The user's JWT only. No database credential or server secret |
| Ticket text | Untrusted data. `wrap_untrusted` and `SECURITY_PREAMBLE`. CD-1013 must not export records |
| Model | Adds judgement in grey areas. Escalation, severity floor, refunds, deletions, disputes, security, and data loss are code |
| Severity | Rules may raise the model score. They never lower it |
| Tenant | Every data table carries `tenant_id`; repository filter, backed by RLS in Postgres where the application role is not a superuser. One enforcement point, never a per-query `WHERE` in a router or agent (D1) |
| Tools | Registry only. Refunds and setting resets require a recorded approval. Arguments need provenance: an id or amount comes from customer context or a tool result, never from ticket text. Every action carries an idempotency key and is read back |
| Customer reply | `validate_customer_output` blocks internal uniform resource locators (URLs), secrets, and another customer's data before the reply is shown |
| Memory | `scrub()` removes card numbers, API keys, and passwords |
| Logs and events | Decisions, tool results, evidence scores, timings, tokens, errors. No raw prompts, hidden chain-of-thought, other customers, or secrets |
| Deploy | Prod uses a reviewed plan and the prod var-file. `--auto-approve` is refused for staging and prod |

---

## 7. Local infrastructure

The Docker stack runs on real services and needs only your Euron key in `.env`. The test suite needs no key and no outside network, but it does need the throwaway PostgreSQL and Redis of `docker-compose.test.yml` (`make test-services`).

| Setting | Docker stack | Tests |
|---|---|---|
| `DEMO_MODE` | `true` | `true` |
| `LLM_PROVIDER` | `euron` (from `.env`) | `fake` |
| `EMBEDDING_PROVIDER` | `euron`, `euri-embedding`, 1024 dimensions | `fake`, 384 dimensions |
| `VECTOR_STORE` | `pgvector` | `memory` (pgvector has its own tests) |
| `DATABASE_URL` | `postgresql+asyncpg://…@postgres:5432/cognidesk` | a new database per fixture on `127.0.0.1:55432` |
| Redis | `redis://redis:6379/0` | `127.0.0.1:56379`, flushed per test |
| Workflow checkpoints | PostgreSQL | PostgreSQL |
| Frontend | `:3000` | n/a |
| Backend | `:8000` (`BACKEND_PORT` moves it) | n/a |

Compose is `frontend → backend → postgres (with pgvector), redis`, plus a `worker` (the backend's code, started with `python -m app.worker`) that runs the workflows the backend queues in Redis and shares the uploaded-documents volume, with `depends_on: service_healthy`, named volumes, and `restart: unless-stopped`. On start the backend creates its tables, seeds the demo data and indexes the knowledge base when the vector table is empty. The worker starts after the backend is healthy.

Images: backend `python:3.12-slim`, non-root user `app`, `HEALTHCHECK` on `/health/live`, build context the repository root. Frontend `node:22-alpine`, `output: "standalone"`, non-root, `HEALTHCHECK` on `/api/health`.

```mermaid
flowchart LR
    Browser(["Browser"])
    subgraph compose["Docker Compose"]
        direction LR
        Web["frontend<br/>:3000"]
        Api["backend<br/>:8000"]
        Worker["worker"]
        PG[("postgres + pgvector")]
        Redis[("redis")]
    end
    Browser --> Web
    Browser -->|"REST"| Api
    Api -->|"queue jobs"| Redis
    Worker -->|"take jobs"| Redis
    Api --> PG
    Worker --> PG
```

Tests do not use this stack: they use `docker-compose.test.yml` (PostgreSQL and Redis), the in-memory vector store and the fake LLM. Row-level security is applied to a real Postgres in a separate check, and the API sets `app.tenant_id` on every transaction. The Docker stack's backend still connects as the superuser, which bypasses the policies, so there the repository filter is the boundary.

---

## 8. Cloud infrastructure

Terraform has one root, `deployment/aws`, with flat files for networking, container registry, secrets, compute, load balancing, monitoring and Redis. Environments are var-files, `deployment/environments/{dev,staging,prod}.tfvars`, not copies of the code. Remote state uses a git-ignored `backend.hcl`. Secrets enter only as `TF_VAR_*`. The root is validated with `make terraform-validate` and never applied. It describes the frontend, backend and worker services, Redis, an S3 bucket for uploads and a Hypertext Transfer Protocol Secure (HTTPS) listener, which needs a certificate and a domain you supply. The services are Elastic Container Registry (ECR), Elastic Container Service (ECS) Fargate and Application Load Balancer (ALB).

Only the **LLM API** and the domain with its certificate stay outside the Terraform. AWS is the only deployment target (the Azure and GCP roots were removed on 2026-12-08). The AWS design is on hold until the owner decides it.

By default background work stays inside the backend process. Checkpoints are in PostgreSQL, so a paused run survives a restart. With `WORKER_MODE=queue` a separate worker process runs the workflows (the Docker stack does this); a queued job is lost only if Redis loses it, and a run still marked running after 15 minutes is treated as dead. An approval nobody decides expires after `APPROVAL_TIMEOUT_MINUTES` (default 1440) and the run escalates.

Image tags equal the git Secure Hash Algorithm (SHA). The image that was tested is the image that ships.

### 8.1 AWS

Step-by-step deployment, prerequisites and known gaps: [`deployment/README.md`](../deployment/README.md). Status: written and validated, never deployed.

| Module | Service |
|---|---|
| Networking | Virtual private cloud (VPC) |
| Container registry | ECR |
| Compute | ECS Fargate: frontend, backend and worker services |
| Database | Supabase PostgreSQL with pgvector (outside AWS; address in Secrets Manager) |
| Uploaded documents | S3 (private, encrypted, versioned) |
| Load balancer | ALB |
| Secrets | Secrets Manager |
| Monitoring | CloudWatch |
| Redis | ElastiCache, from the shared redis module |
| External | LLM API |

```mermaid
flowchart TB
    Users(["Support agents"]) -->|"HTTPS"| ALB
    GH["GitHub Actions (OIDC)"] -->|"push image"| ECR["ECR"]
    subgraph vpc["AWS VPC"]
        ALB["Application Load Balancer"]
        subgraph ecs["ECS Fargate"]
            direction LR
            WebTask["Frontend task"]
            ApiTask["Backend task"]
            Worker["Worker task"]
        end
        Cache[("ElastiCache Redis")]
        Secrets["Secrets Manager"]
        Logs["CloudWatch"]
    end
    ECR --> ecs
    ALB --> WebTask
    ALB --> ApiTask
    ApiTask --> Cache
    ApiTask --> Secrets
    ApiTask -.-> Logs
    ApiTask --> DB[("Supabase PostgreSQL + pgvector")]
    ApiTask --> Files[("S3 documents")]
    Worker --> Cache
    Worker --> DB
    Worker --> Files
    ApiTask --> LLM["LLM API"]
```

---

## 9. Delivery pipeline

GitHub Actions. The workflow files are written and none has been verified on GitHub; deployment also needs OpenID Connect (OIDC) configured:

| Workflow | Does |
|---|---|
| `test.yml` | ruff, pytest, npm lint, test, and build |
| `security.yml` | gitleaks, pip-audit, Trivy, checkov |
| `docker-build.yml` | Image build |
| `terraform-validate.yml` | `terraform validate` |
| `_deploy.yml` | `bootstrap-registry` → `build-and-push` → `plan` → human approval → `apply` → `smoke` |

Prod apply uses the GitHub Environment `prod-apply` with required reviewers. Cloud auth is OIDC. There are no long-lived cloud keys.

Scripts under `deployment/scripts/` are `deploy`, `build_and_push`, `smoke_test`, `rollback`, and `destroy`. Each takes `<cloud> <env>`. The script itself refuses `--auto-approve` for staging and prod.

```mermaid
flowchart LR
    Push(["Push to main"]) --> checks
    subgraph checks["Checks"]
        direction TB
        T["test.yml"]
        S["security.yml"]
        I["docker-build.yml"]
        F["terraform-validate.yml"]
    end
    checks --> B["Build and push image"] --> P["Terraform plan"] --> G{{"Human approval"}} --> A["Apply"] --> M["Smoke test"]
```

Stage 17, the deployment agent in `../deployment-agent/`, is optional and is not required to finish the support platform. It may only call allow-listed scripts, never shell commands composed by a model. One session is one project, one cloud, and one environment.

---

## 10. Observability

JSON logs include `request_id` and `workflow_id` on every line.

`WorkflowTracer` writes `workflow_events` and never raises. Event names: `node_started`, `node_completed`, `tool_called`, `llm_called`, `approval_requested`, `approval_resolved`, `error`, `workflow_completed`.

Operators can see decisions, tool calls and results, evidence with scores, node timings, token counts, and errors. They cannot see raw prompts, hidden chain-of-thought, other customers' data, or secrets.

Token cost is an estimate. The fake provider records `0.0`. LangSmith is off unless `LANGCHAIN_TRACING_V2` and `LANGCHAIN_API_KEY` are set. The project name is `cognidesk-support`.

Business metrics are tracked and are not hard-coded: share of tickets resolved without a human edit, median time to first response, escalation precision, and refund approvals per week. Refunds are never zero-touch.

---

## 11. What is intentionally absent

- A customer-facing chat widget.
- Real email delivery and real refunds.
- Languages other than English.
- A live test of the S3 adapter and of any AWS resource.
- The Stage 17 deployment agent, until stages 13–16 exist.
- Any claim that these diagrams have been applied to a live account.
