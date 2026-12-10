# CogniDesk AI project tree

_Generated from the files Git tracks or would track (ignored files are left out), on 2026-12-10._ 460 files.

CogniDesk AI is a support-resolution platform: a Next.js console, a FastAPI backend, a LangGraph workflow with six specialist agents,
PostgreSQL with pgvector, Redis, and a Docker Compose stack for local use. The cloud design (Amazon Web Services with Supabase
PostgreSQL) is written and validated but not deployed. The architecture is in [`docs/05_ARCHITECTURE.md`](docs/05_ARCHITECTURE.md).

```text
├── .claude/  # Claude Code settings, agents, skills and rules for this project
│   ├── agents/
│   │   ├── _TEMPLATE.md
│   │   ├── code-reviewer.md
│   │   ├── Explore.md
│   │   ├── implementer.md
│   │   ├── log-triage.md
│   │   ├── opus-consultant.md
│   │   ├── planner.md
│   │   └── test-engineer.md
│   ├── hooks/
│   │   └── pre-commit.sh
│   ├── plans/
│   │   └── .gitkeep
│   ├── rules/
│   │   ├── cost-and-delegation.md
│   │   ├── mcp.md
│   │   ├── python.md
│   │   ├── rag.md
│   │   └── tests.md
│   ├── skills/
│   │   ├── cognidesk-support/
│   │   │   └── SKILL.md
│   │   ├── consult-opus/
│   │   │   └── SKILL.md
│   │   ├── cost-report/
│   │   │   └── SKILL.md
│   │   ├── implement/
│   │   │   └── SKILL.md
│   │   ├── phase-docs/
│   │   │   └── SKILL.md
│   │   ├── plan/
│   │   │   └── SKILL.md
│   │   ├── pr-review/
│   │   │   └── SKILL.md
│   │   ├── review/
│   │   │   └── SKILL.md
│   │   └── test/
│   │       └── SKILL.md
│   └── settings.json
├── .githooks/  # Git hook that stamps document dates on commit
│   └── pre-commit
├── .github/  # GitHub Actions workflows
│   └── workflows/
│       ├── _deploy.yml
│       ├── docker-build.yml
│       ├── security.yml
│       ├── terraform-validate.yml
│       └── test.yml
├── agents/  # LangGraph workflow, the six specialist agents, rules and prompts
│   ├── nodes/  # One file per workflow step
│   │   ├── __init__.py
│   │   ├── common.py
│   │   ├── decision.py
│   │   ├── escalation.py
│   │   ├── human_approval.py
│   │   ├── investigate.py
│   │   └── supervisor.py
│   ├── specialists/  # The six specialist agents
│   │   ├── __init__.py
│   │   ├── common.py
│   │   ├── customer.py
│   │   ├── escalation.py
│   │   ├── knowledge.py
│   │   ├── resolution.py
│   │   ├── supervisor.py
│   │   └── troubleshooting.py
│   ├── __init__.py
│   ├── checkpointer.py
│   ├── graph.py
│   ├── prompts.py
│   ├── rules.py
│   └── state.py
├── backend/  # FastAPI application (the programming interface)
│   ├── app/
│   │   ├── api/  # Web routes: requests, validation, sign-in checks, roles
│   │   │   ├── __init__.py
│   │   │   ├── agents.py
│   │   │   ├── analytics.py
│   │   │   ├── approvals.py
│   │   │   ├── audit.py
│   │   │   ├── auth.py
│   │   │   ├── customers.py
│   │   │   ├── dashboard.py
│   │   │   ├── health.py
│   │   │   ├── knowledge.py
│   │   │   ├── mcp.py
│   │   │   ├── policies.py
│   │   │   ├── settings.py
│   │   │   ├── tickets.py
│   │   │   └── workflow.py
│   │   ├── core/  # Settings, database, security, language model factory, logging, guardrails, tracing
│   │   │   ├── __init__.py
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── injection_guard.py
│   │   │   ├── llm.py
│   │   │   ├── llm_router.py
│   │   │   ├── logging.py
│   │   │   ├── observability.py
│   │   │   ├── output_validation.py
│   │   │   ├── passwords.py
│   │   │   ├── readiness.py
│   │   │   ├── redis.py
│   │   │   ├── scrub.py
│   │   │   └── security.py
│   │   ├── middleware/  # Request identifier, rate limit, audit log
│   │   │   ├── __init__.py
│   │   │   ├── audit.py
│   │   │   ├── rate_limit.py
│   │   │   └── request_id.py
│   │   ├── models/  # Database tables (SQLAlchemy)
│   │   │   ├── __init__.py
│   │   │   └── entities.py
│   │   ├── repositories/  # All database queries; the only place the tenant filter lives
│   │   │   ├── __init__.py
│   │   │   ├── approvals.py
│   │   │   ├── audit.py
│   │   │   ├── base.py
│   │   │   ├── customers.py
│   │   │   ├── documents.py
│   │   │   ├── memory.py
│   │   │   ├── profiles.py
│   │   │   ├── reference.py
│   │   │   ├── tenants.py
│   │   │   ├── tickets.py
│   │   │   └── workflow.py
│   │   ├── schemas/  # Request and response shapes (Pydantic)
│   │   │   ├── __init__.py
│   │   │   ├── analytics.py
│   │   │   ├── approval.py
│   │   │   ├── audit.py
│   │   │   ├── auth.py
│   │   │   ├── common.py
│   │   │   ├── customer.py
│   │   │   ├── dashboard.py
│   │   │   ├── health.py
│   │   │   ├── knowledge.py
│   │   │   ├── mcp.py
│   │   │   ├── policy.py
│   │   │   ├── settings.py
│   │   │   ├── ticket.py
│   │   │   ├── ticket_detail.py
│   │   │   └── workflow.py
│   │   ├── services/  # Business operations that join repositories and the workflow
│   │   │   ├── __init__.py
│   │   │   ├── agent_service.py
│   │   │   ├── analytics_service.py
│   │   │   ├── approval_service.py
│   │   │   ├── audit_service.py
│   │   │   ├── auth_service.py
│   │   │   ├── customer_memory_service.py
│   │   │   ├── customer_service.py
│   │   │   ├── dashboard_service.py
│   │   │   ├── document_storage.py
│   │   │   ├── ingestion_service.py
│   │   │   ├── job_queue.py
│   │   │   ├── knowledge_service.py
│   │   │   ├── policy_service.py
│   │   │   ├── retrieval_cache.py
│   │   │   ├── seed_service.py
│   │   │   ├── settings_service.py
│   │   │   ├── ticket_service.py
│   │   │   ├── tool_service.py
│   │   │   ├── user_admin.py
│   │   │   └── workflow_service.py
│   │   ├── tools/  # Tools the agents may call, their approval policy and the registry
│   │   │   ├── __init__.py
│   │   │   ├── context.py
│   │   │   ├── factory.py
│   │   │   ├── idempotency.py
│   │   │   ├── policy.py
│   │   │   ├── read_tools.py
│   │   │   ├── registry.py
│   │   │   └── write_tools.py
│   │   ├── __init__.py
│   │   ├── main.py
│   │   └── worker.py
│   └── Dockerfile
├── database/  # Schema copies, row-level security policies, seed data and Alembic migrations
│   ├── alembic/  # Migrations that build and change the database
│   │   ├── versions/
│   │   │   ├── 0001_initial.py
│   │   │   ├── 0002_row_level_security.py
│   │   │   └── 0003_profile_password.py
│   │   ├── env.py
│   │   └── script.py.mako
│   ├── migrations/
│   │   ├── 0001_initial.sql
│   │   └── 0002_knowledge_documents.sql
│   ├── rls_policies.sql
│   ├── schema.sql
│   └── seed.sql
├── datasets/  # Evaluation and red-team test cases
│   ├── eval_cases.json
│   └── red_team_cases.json
├── deployment/  # Amazon Web Services (AWS) delivery: Terraform, scripts, guide
│   ├── aws/  # Terraform for AWS (written and validated, never applied)
│   │   ├── .terraform.lock.hcl
│   │   ├── main.tf
│   │   ├── outputs.tf
│   │   └── variables.tf
│   ├── environments/  # Non-secret sizing for dev, staging and prod
│   │   ├── dev.tfvars
│   │   ├── prod.tfvars
│   │   └── staging.tfvars
│   ├── scripts/  # deploy, build and push, smoke test, rollback, destroy
│   │   ├── build_and_push.sh
│   │   ├── deploy.sh
│   │   ├── destroy.sh
│   │   ├── rollback.sh
│   │   └── smoke_test.sh
│   └── README.md
├── docs/  # Product, design, architecture and user documents
│   ├── adr/  # Architecture decision records, one per file
│   │   ├── 0001-tenant-id-on-every-table.md
│   │   ├── 0002-langgraph-supervisor-with-six-specialists.md
│   │   ├── 0003-policy-decided-by-rules-not-the-model.md
│   │   ├── 0004-tools-run-in-process-through-one-registry.md
│   │   ├── 0005-vector-store-behind-a-protocol.md
│   │   ├── 0006-sqlite-for-the-demo-postgres-for-the-cloud.md
│   │   ├── 0007-workflows-run-in-the-backend-process.md
│   │   ├── 0008-a-prohibited-risk-tier.md
│   │   ├── 0009-write-capable-mcp-servers.md
│   │   ├── 0010-model-tiering-and-a-gateway.md
│   │   ├── 0011-kubernetes-and-helm.md
│   │   ├── 0012-the-harder-evaluation-bar-and-a-red-team-set.md
│   │   ├── 0013-postgresql-pgvector-redis-and-s3.md
│   │   ├── 0014-the-application-checks-its-own-passwords.md
│   │   ├── 0015-supabase-postgresql-as-the-cloud-database.md
│   │   └── README.md
│   ├── 01_BRD.md
│   ├── 02_PRD.md
│   ├── 03_HLD.md
│   ├── 04_LLD.md
│   ├── 05_ARCHITECTURE.md
│   ├── 06_API_CONTRACT.md
│   ├── 07_GIT_WORKFLOW.md
│   ├── 08_CLAUDE_SETUP.md
│   ├── 09_PHASE_DOCUMENTATION.md
│   ├── 11_USER_GUIDE.md
│   ├── 12_GLOSSARY.md
│   └── 13_MCP_INTEGRATION.md
├── frontend/  # Next.js console (what support agents use)
│   ├── __tests__/  # Unit tests for the frontend
│   │   ├── api.test.ts
│   │   ├── auth_format.test.ts
│   │   ├── diagnosis.test.tsx
│   │   ├── EmptyState.test.tsx
│   │   ├── ingestion-status.test.tsx
│   │   ├── nav.test.ts
│   │   ├── StatusPill.test.tsx
│   │   └── WorkflowSteps.test.tsx
│   ├── app/  # Pages (App Router)
│   │   ├── (dashboard)/
│   │   │   ├── agents/
│   │   │   │   └── page.tsx
│   │   │   ├── analytics/
│   │   │   │   └── page.tsx
│   │   │   ├── approvals/
│   │   │   │   └── page.tsx
│   │   │   ├── audit/
│   │   │   │   └── page.tsx
│   │   │   ├── customers/
│   │   │   │   ├── [id]/
│   │   │   │   │   └── page.tsx
│   │   │   │   └── page.tsx
│   │   │   ├── dashboard/
│   │   │   │   └── page.tsx
│   │   │   ├── escalations/
│   │   │   │   └── page.tsx
│   │   │   ├── knowledge/
│   │   │   │   ├── [id]/
│   │   │   │   │   └── page.tsx
│   │   │   │   ├── config/
│   │   │   │   │   └── page.tsx
│   │   │   │   ├── documents/
│   │   │   │   │   ├── [id]/
│   │   │   │   │   │   └── page.tsx
│   │   │   │   │   └── page.tsx
│   │   │   │   ├── jobs/
│   │   │   │   │   └── page.tsx
│   │   │   │   ├── playground/
│   │   │   │   │   └── page.tsx
│   │   │   │   ├── layout.tsx
│   │   │   │   └── page.tsx
│   │   │   ├── policies/
│   │   │   │   └── page.tsx
│   │   │   ├── settings/
│   │   │   │   └── page.tsx
│   │   │   ├── tickets/
│   │   │   │   ├── [id]/
│   │   │   │   │   └── page.tsx
│   │   │   │   └── page.tsx
│   │   │   └── layout.tsx
│   │   ├── api/
│   │   │   └── health/
│   │   │       └── route.ts
│   │   ├── login/
│   │   │   └── page.tsx
│   │   ├── globals.css
│   │   ├── icon.svg
│   │   ├── landing.css
│   │   ├── layout.tsx
│   │   └── page.tsx
│   ├── components/  # Layout, ticket screen parts and the small interface kit
│   │   ├── landing/
│   │   │   └── LandingEffects.tsx
│   │   ├── layout/
│   │   │   ├── AppShell.tsx
│   │   │   ├── nav.ts
│   │   │   └── Sidebar.tsx
│   │   ├── tickets/
│   │   │   ├── ActionCard.tsx
│   │   │   ├── ApprovalDiff.tsx
│   │   │   ├── DiagnosisPanel.tsx
│   │   │   ├── EvidencePanel.tsx
│   │   │   ├── TicketTimeline.tsx
│   │   │   └── WorkflowSteps.tsx
│   │   └── ui/
│   │       ├── Button.tsx
│   │       ├── Card.tsx
│   │       ├── DataState.tsx
│   │       ├── EmptyState.tsx
│   │       ├── IngestionStatus.tsx
│   │       ├── KPIStatCards.tsx
│   │       ├── PagePlaceholder.tsx
│   │       ├── RiskBadge.tsx
│   │       ├── ScrollToTop.tsx
│   │       ├── Spinner.tsx
│   │       └── StatusPill.tsx
│   ├── e2e/  # Browser tests (Playwright), run by hand
│   │   ├── console.spec.ts
│   │   └── full.spec.ts
│   ├── lib/  # Typed API client, types, hooks, formatters
│   │   ├── api.ts
│   │   ├── auth.tsx
│   │   ├── cn.ts
│   │   ├── diagnosis.ts
│   │   ├── format.ts
│   │   ├── hooks.ts
│   │   └── types.ts
│   ├── public/
│   │   └── brand/
│   │       ├── logo-header.png
│   │       └── logo.png
│   ├── .dockerignore
│   ├── Dockerfile
│   ├── eslint.config.mjs
│   ├── next-env.d.ts
│   ├── next.config.mjs
│   ├── package-lock.json
│   ├── package.json
│   ├── playwright.config.ts
│   ├── postcss.config.mjs
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   └── vitest.config.mts
├── integrations/  # Mock outside systems and the optional read-only Model Context Protocol (MCP) server
│   ├── mcp/  # The MCP server for outside assistants such as Claude Desktop
│   │   ├── __init__.py
│   │   ├── client_example.py
│   │   ├── security.py
│   │   └── server.py
│   ├── mock/
│   │   ├── __init__.py
│   │   └── services.py
│   ├── __init__.py
│   ├── factory.py
│   └── protocols.py
├── memory/  # Short-term (Redis) and long-term (database) customer memory
│   ├── __init__.py
│   ├── long_term.py
│   ├── memory_service.py
│   └── short_term.py
├── rag/  # Retrieval-augmented generation: chunking, embeddings, vector store, search, document extraction
│   ├── __init__.py
│   ├── chunking.py
│   ├── embeddings.py
│   ├── extract.py
│   ├── ingest.py
│   ├── retriever.py
│   └── vector_store.py
├── sample_data/  # Demo tickets, customers, subscriptions and the 15 help articles
│   ├── knowledge_base/  # The 15 built-in help articles (Markdown)
│   │   ├── account-deletion-and-data-erasure.md
│   │   ├── api-keys-and-authentication.md
│   │   ├── api-rate-limits.md
│   │   ├── dark-mode-and-feature-requests.md
│   │   ├── data-loss-and-restore.md
│   │   ├── external-sharing-permissions.md
│   │   ├── invoices-and-plan-changes.md
│   │   ├── mfa-recovery.md
│   │   ├── payment-disputes.md
│   │   ├── refunds-and-seat-billing.md
│   │   ├── slack-integration.md
│   │   ├── sso-login-failures.md
│   │   ├── storage-quota.md
│   │   ├── suspicious-logins-security.md
│   │   └── workspace-roles-and-permissions.md
│   ├── customers.json
│   ├── incidents.json
│   ├── previous_resolutions.json
│   ├── products.json
│   ├── profiles.json
│   ├── subscriptions.json
│   ├── tickets.json
│   └── workspaces.json
├── scripts/  # Helper scripts: demo, token for the MCP server, document stamping and checks
│   ├── claude_usage/
│   │   └── README.md
│   ├── check_phase_docs.py
│   ├── demo.py
│   ├── mcp_token.py
│   ├── stamp_docs.py
│   └── test_services.py
├── tests/  # Automated tests (need the throwaway PostgreSQL and Redis from docker-compose.test.yml)
│   ├── agents/
│   │   ├── conftest.py
│   │   ├── test_agent_tiers.py
│   │   ├── test_customer.py
│   │   ├── test_escalation.py
│   │   ├── test_knowledge_agent.py
│   │   ├── test_resolution.py
│   │   ├── test_supervisor.py
│   │   └── test_troubleshooting.py
│   ├── api/
│   │   ├── conftest.py
│   │   ├── test_analytics.py
│   │   ├── test_audit.py
│   │   ├── test_audit_api.py
│   │   ├── test_auth.py
│   │   ├── test_auth_routes.py
│   │   ├── test_customer_memory_erasure.py
│   │   ├── test_customers.py
│   │   ├── test_dashboard.py
│   │   ├── test_health.py
│   │   ├── test_knowledge.py
│   │   ├── test_knowledge_documents.py
│   │   ├── test_mcp_tools.py
│   │   ├── test_password_login.py
│   │   ├── test_policies.py
│   │   ├── test_rate_limit.py
│   │   ├── test_settings_api.py
│   │   ├── test_startup_seed.py
│   │   ├── test_ticket_actions.py
│   │   ├── test_ticket_filters.py
│   │   └── test_tickets.py
│   ├── deployment/
│   │   ├── test_compose.py
│   │   ├── test_delivery.py
│   │   └── test_dockerfiles.py
│   ├── evaluation/
│   │   ├── conftest.py
│   │   ├── test_eval_cases.py
│   │   ├── test_eval_thresholds.py
│   │   └── test_red_team.py
│   ├── integrations/
│   │   └── test_mock_integrations.py
│   ├── rag/
│   │   ├── test_chunking.py
│   │   ├── test_euron_embeddings.py
│   │   ├── test_ingest.py
│   │   ├── test_relevance_cutoff.py
│   │   ├── test_retriever.py
│   │   ├── test_snippet.py
│   │   └── test_vector_store.py
│   ├── unit/
│   │   ├── repositories/
│   │   │   ├── conftest.py
│   │   │   ├── test_repositories_approvals.py
│   │   │   ├── test_repositories_audit.py
│   │   │   ├── test_repositories_base.py
│   │   │   ├── test_repositories_customer_context.py
│   │   │   ├── test_repositories_customers.py
│   │   │   ├── test_repositories_layering.py
│   │   │   ├── test_repositories_memory.py
│   │   │   ├── test_repositories_profiles.py
│   │   │   ├── test_repositories_reference.py
│   │   │   ├── test_repositories_tenant_isolation.py
│   │   │   ├── test_repositories_tickets.py
│   │   │   └── test_repositories_workflow.py
│   │   ├── conftest.py
│   │   ├── sql_ddl.py
│   │   ├── test_adr.py
│   │   ├── test_common_schemas.py
│   │   ├── test_config_logging.py
│   │   ├── test_cost_reporting.py
│   │   ├── test_database.py
│   │   ├── test_database_url.py
│   │   ├── test_docs_folder.py
│   │   ├── test_document_storage_extract.py
│   │   ├── test_document_storage_s3.py
│   │   ├── test_entities.py
│   │   ├── test_env_settings.py
│   │   ├── test_evidence_links.py
│   │   ├── test_harness.py
│   │   ├── test_injection.py
│   │   ├── test_job_queue.py
│   │   ├── test_llm.py
│   │   ├── test_llm_router.py
│   │   ├── test_long_term.py
│   │   ├── test_makefile.py
│   │   ├── test_mcp_security.py
│   │   ├── test_mcp_server.py
│   │   ├── test_mcp_stdio.py
│   │   ├── test_memory_service.py
│   │   ├── test_migrations.py
│   │   ├── test_output_validation.py
│   │   ├── test_phase_doc_checks.py
│   │   ├── test_phase_docs.py
│   │   ├── test_read_tools.py
│   │   ├── test_readme.py
│   │   ├── test_repo_hygiene.py
│   │   ├── test_rls_policies.py
│   │   ├── test_row_level_security.py
│   │   ├── test_rules.py
│   │   ├── test_sample_data.py
│   │   ├── test_schema_sql.py
│   │   ├── test_scrub.py
│   │   ├── test_seed_service.py
│   │   ├── test_seed_sql.py
│   │   ├── test_short_term.py
│   │   ├── test_sql_ddl_parser.py
│   │   ├── test_stamp_docs.py
│   │   ├── test_tenant_session.py
│   │   ├── test_ticket_customer_schemas.py
│   │   ├── test_tool_policy.py
│   │   ├── test_tool_registry.py
│   │   ├── test_tracker.py
│   │   └── test_write_tools.py
│   ├── workflow/
│   │   ├── conftest.py
│   │   ├── test_demo_script.py
│   │   ├── test_graph_run.py
│   │   ├── test_risk_check_timing.py
│   │   └── test_state_and_graph.py
│   ├── conftest.py
│   ├── LOCAL_VERIFICATION_CHECKLIST.md
│   └── pg.py
├── .dockerignore
├── .env.example
├── .gitattributes
├── .gitignore
├── .python-version
├── alembic.ini
├── CLAUDE.md
├── docker-compose.test.yml
├── docker-compose.yml
├── Makefile
├── MEMORY.md
├── PLAN.md
├── pyproject.toml
├── README.md
├── TASKS.md
└── uv.lock
```

## Folders that exist on a developer machine but are not in Git

| Folder or file | Why |
|---|---|
| `.env` | Your real settings and keys. Never committed; copy `.env.example` to create it |
| `.venv/`, `node_modules/`, `.next/` | Installed packages and build output |
| `data/` | Uploaded documents when the backend runs outside Docker |
| `internal/` | Private per-phase documents, kept local only |
| `.claude/plans/`, `.euron/` | Local working files and tool settings |
| `deployment/aws/.terraform/`, `backend.hcl`, `terraform.tfvars` | Terraform downloads and your real state and variable settings |
