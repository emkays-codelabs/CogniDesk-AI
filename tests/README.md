# Tests

Where every test lives and how to run it. All commands run from the repository root unless stated.

## Backend (pytest) — this folder

| Folder | Proves |
|---|---|
| `unit/` | guardrails, tool policy, rules, configuration, migrations, repositories, the Model Context Protocol (MCP) server, document checks |
| `api/` | routes, sign-in, role-based access control, rate limit, audit |
| `rag/` | chunking, retrieval, relevance cut-off |
| `agents/`, `workflow/` | the specialist agents, graph routing, pause and resume |
| `evaluation/` | evaluation thresholds and the red-team set |
| `integrations/` | mock integrations |
| `deployment/` | Docker, Compose, Terraform, scripts and workflow files (static checks only) |

The tests need no API key and no outside network, but they do need the throwaway PostgreSQL and Redis from `docker-compose.test.yml` (ports 55432 and 56379).

```bash
make test-services                 # start the throwaway PostgreSQL and Redis
uv run python -m pytest tests      # whole suite (about 12 minutes)
uv run python -m pytest tests/deployment tests/unit/test_repo_hygiene.py   # fast subset
make test                          # both steps in one command
make lint                          # Ruff
```

## Deployment checks — `tests/deployment/`

These read files only. They do not plan or apply Terraform and do not run a workflow. Other checks, run by hand:

```bash
make terraform-validate                                  # Terraform format and validate, nothing applied
uvx --from actionlint-py actionlint.exe .github/workflows/*.yml
bash -n deployment/scripts/*.sh                          # shell syntax
DATABASE_URL='postgresql+asyncpg://...' uv run python scripts/check_database.py   # a hosted database (rolled back)
BASE_URL=http://localhost:8000 make smoke                # smoke test against a running stack
```

## Frontend — `frontend/` (not here)

The frontend tests stay inside `frontend/` because Node resolves modules from `frontend/node_modules`.

| Location | Kind | Command (from `frontend/`) |
|---|---|---|
| `frontend/__tests__/` | component and client tests (Vitest) | `npm run test -- --run` |
| `frontend/e2e/` | headed browser test (Playwright), needs the Docker stack running | `npm run e2e` |
| (whole app) | lint and type check and build | `npm run lint`, `npx tsc --noEmit`, `npm run build` |

`LOCAL_VERIFICATION_CHECKLIST.md` in this folder is a manual checklist for a local run.
