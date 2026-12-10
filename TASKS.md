# CogniDesk AI — Task tracker

_Last updated: 2026-12-10 23:37 +0530_

> Concise checklist for GitHub-visible progress.
> Task definitions record how each task was built; since 2026-12-08 SQLite, fakeredis and Qdrant are replaced by PostgreSQL (with pgvector) and Redis, and only AWS Terraform remains.
> Full plan and phase exit criteria: `PLAN.md` · Status and decisions: `MEMORY.md` · Spec: `CLAUDE.md`

**Branch convention:** `feature/<name>` for product work, `docs/<name>` for documents and `chore/<name>` for tooling (one branch per sub-task; since 2026-12-05 there is a single branch, `main`, and work is committed to it)
**Status:** `Pending ❌` · `Completed ✅`

Sub-tasks in the same phase that do not share files can be open at the same time. Do not stack a branch on another feature branch. Merge the listed predecessor first when a row names one.

`PLAN.md` holds each phase's exit criteria. This file is the execution order, arranged so a phase waits only on the contract it uses.

---

> **Current stack (2026-12-08).** PostgreSQL with pgvector, Redis, own password sign-in, Euron models and AWS only. Rows below that mention SQLite, Qdrant, Supabase, Azure or Google Cloud record what was true when they were written.

## Beginning to end

**Start at `P1-1`. The project is finished when every task below is Completed ✅ and the “Finished when” list near the end of this file is true.**

Work every task the same way:

1. Create the branch named in the task's row (`feature/<name>`, `docs/<name>` or `chore/<name>`) from an up-to-date `main`.
2. Read the task's definition below, the phase in `PLAN.md`, and the matching section of `CLAUDE.md`.
3. Write the test first and name the requirement (F1–F14, N1–N8) it proves. Watch it fail.
4. Implement until the test passes. Keep the layers in `CLAUDE.md` §4.2.
5. Run the checks for the area (`make test`, `make lint`, and the frontend commands for user interface (UI) work).
6. Open a pull request into `main`. **The same pull request must update this file:** set the task's row to Completed ✅ and update the Progress summary (its phase count and the total). Add a line to the Honest status in `MEMORY.md`, saying only what was run. When a whole phase is done, also update the Build phases table in `PLAN.md`. A task is not done until its pull request includes this; it counts as complete when the pull request merges.

**Order.** A task can start once everything it **Needs** has merged. Tasks in the same wave have no dependency on each other and can run in parallel; each task's **Needs** line is authoritative.

**Expected small conflicts.** Most tasks add packages, so `pyproject.toml` and `uv.lock` will conflict when branches overlap: rebase, then run `uv lock`. Every application programming interface (API) task registers a router in `main.py`, and several tasks add a `Makefile` target. Resolve these by keeping both sides.

| Wave | Tasks that can start |
|---|---|
| 1 | `P1-1` |
| 2 | `P1-3`, `P1-4`, `P2-1` |
| 3 | `P1-2`, `P2-2`, `P2-3`, `P4-1`, `P7-1`, `P7-2`, `P7-3`, `P7-4` |
| 4 | `P2-4`, `P3-1`, `P3-3`, `P6-1`, `P6-4`, `P8-2`, `P12-1`, `P12-2` |
| 5 | `P3-2`, `P3-4`, `P4-2`, `P4-3`, `P5-1`, `P6-3`, `P8-1`, `P14-2` |
| 6 | `P4-4`, `P4-5`, `P5-2`, `P8-3`, `P12-3`, `P14-3`, `P14-4` |
| 7 | `P5-3`, `P12-4`, `P14-5` |
| 8 | `P5-4`, `P6-2` |
| 9 | `P6-5`, `P9-1` |
| 10 | `P9-2`, `P9-3`, `P9-4`, `P9-5`, `P9-6`, `P9-7`, `P9-8`, `P9-9`, `P9-10`, `P10-1` |
| 11 | `P10-2`, `P10-3`, `P10-4`, `P10-6` |
| 12 | `P10-5` |
| 13 | `P10-7`, `P11-1`, `P11-3`, `P13-1` |
| 14 | `P11-2`, `P11-4`, `P11-6`, `P13-2` |
| 15 | `P11-5`, `P13-3` |
| 16 | `P13-4`, `P14-1` |

The longest dependency chain is 16 tasks long.

---

## Phase 1 — Runtime skeleton

> Depends on: nothing. Unblocks: every later phase.
> Merge order: P1-1 first. P1-3 and P1-4 in parallel after it. P1-2 after P1-3, because its tests use the harness's `client` fixture.
> Tooling and documents: P1-5, P1-6, P1-7, P1-8, P1-9, P1-10, P1-11, P1-12, P1-13, P1-14, P1-15, P1-16, P1-17, P1-18 and P1-19 are developer tooling and documents. They change no application code, are not in the waves above, and each names its own predecessor.

| Task | Covers | Branch | Status |
|------|--------|--------|--------|
| P1-1 · Settings and JavaScript Object Notation (JSON) logging | F14 | `feature/backend-config-logging` | Completed ✅ |
| P1-2 · Health routes and request-id middleware | N3 | `feature/backend-health-request-id` | Completed ✅ |
| P1-3 · Offline pytest harness | F14 | `feature/test-harness-offline` | Completed ✅ |
| P1-4 · Makefile and `.env.example` | F14 | `feature/makefile-env-example` | Completed ✅ |
| P1-5 · Document timestamps (pre-commit hook) | — | `feature/doc-timestamps` | Completed ✅ |
| P1-6 · Claude Code cost governance | — | `feature/cost-governance` | Completed ✅ |
| P1-7 · Numbered document names | — | `feature/docs-file-names` | Completed ✅ |
| P1-8 · Phase documentation workflow | — | `docs/phase-documentation-spec` | Completed ✅ |
| P1-9 · Phase 1 documents | — | `docs/phase-1-documents` | Completed ✅ |
| P1-10 · Mid-phase documentation trigger | — | `docs/mid-phase-doc-trigger` | Completed ✅ |
| P1-11 · Per-phase documentation layout | — | `docs/phase-1-documents` | Completed ✅ |
| P1-12 · Zero-padded phase folders | — | `docs/zero-pad-phase-folders` | Completed ✅ |
| P1-13 · Professional README | — | `docs/professional-readme` | Completed ✅ |
| P1-14 · Audit fixes and decision records | — | `docs/audit-fixes` | Completed ✅ |
| P1-15 · Ignore the local prompt note | — | `chore/ignore-prompt-note` | Completed ✅ |
| P1-16 · Design documents in docs/design/ | — | `docs/design-folder` | Completed ✅ |
| P1-17 · Ignore CLAUDE.local.md, track .claude/commands/ | — | `chore/gitignore-claude-local` | Completed ✅ |
| P1-18 · Refresh the Phase 1 documents | — | `docs/refresh-phase01` | Completed ✅ |
| P1-19 · Communication rule in CLAUDE.md | — | `chore/claude-md-communication` | Completed ✅ |

#### Task definitions

**P1-1 · Settings and JavaScript Object Notation (JSON) logging**
- **Needs:** nothing
- **Build:** Cached `get_settings()` with every variable in `CLAUDE.md` §10.1 (secrets and uniform resource locator (URL) passwords redacted in `model_dump()`), and JSON logging with `request_id` and `workflow_id` bound through `log_context()`.
- **Files:** `backend/app/__init__.py`, `backend/app/core/__init__.py`, `backend/app/core/config.py`, `backend/app/core/logging.py`, `tests/unit/test_config_logging.py`, `pyproject.toml` (the `pydantic-settings` dependency, pytest `pythonpath`, and Ruff `src` so `app` imports resolve)
- **Done when:** Settings read `DEMO_MODE` and `LLM_PROVIDER` from the environment; `model_dump()` hides secrets and URL passwords; every log line carries `request_id` and `workflow_id` (`null` when unset).

**P1-2 · Health routes and request-id middleware**
- **Needs:** `P1-1`, `P1-3`
- **Build:** `GET /health`, `GET /health/live` (no I/O), `GET /health/ready` (configuration probes, 503 when degraded), and `RequestIdMiddleware` that echoes a safe `X-Request-ID` (1–128 chars of `A-Za-z0-9._:-`) or issues a universally unique identifier (UUID). Cross-Origin Resource Sharing (CORS) is outermost and exposes the header.
- **Files:** `backend/app/main.py`, `backend/app/api/health.py`, `backend/app/schemas/health.py`, `backend/app/core/readiness.py`, `backend/app/middleware/request_id.py` (plus the `__init__.py` files), `tests/api/test_health.py`
- **Done when:** Every response, including 404 and 500, carries `X-Request-ID`; `/health` and `/health/live` call no dependency; `/health/ready` returns 503 when a check fails and never shows a URL, password, or key.

**P1-3 · Offline pytest harness**
- **Needs:** `P1-1`
- **Build:** The offline test harness: environment fixed before `app` is imported (`DEMO_MODE=true`, `LLM_PROVIDER=fake`, `VECTOR_STORE=memory`, `USE_FAKE_REDIS=true`, temp SQLite, `CHECKPOINT_DB_PATH=:memory:`), every credential blanked so a key exported in the shell cannot reach a test, a guard that fails any attempt to reach a non-local host (loopback still works), a `client` fixture that imports `create_app` lazily and skips with a clear reason until the app exists (so the harness can land first; P1-14 later made it import the app directly, so a broken import fails), and pytest `asyncio_mode = "auto"` with session loop scope.
- **Files:** `tests/conftest.py`, `tests/unit/test_harness.py`, `pyproject.toml` (pytest `asyncio_mode` and session loop scope, and the `pytest-asyncio` and `httpx` dev dependencies; `pythonpath` already set by P1-1)
- **Done when:** `pytest` passes with no network and no API key; a test that changes environment variables sees the change after `get_settings.cache_clear()`.

**P1-4 · Makefile and `.env.example`**
- **Needs:** `P1-1`
- **Build:** `.env.example` listing every §10.1 variable with placeholders only (removed on 2026-11-27 at the owner's request: `.env` is now the only environment file), and a `Makefile` with `setup`, `backend`, `test`, `lint` and `format` (later phases add `seed`, `ingest`, `demo`, `mcp`, `smoke`, `terraform-validate`). Every recipe calls only `uv`, so the targets run in cmd.exe, PowerShell and sh alike (`setup` once copied `.env.example` to `.env` through Python; it now only runs `uv sync` and sets the git hooks path).
- **Files:** `.env.example` (removed, then re-created 2026-11-27 as a placeholders-only template), `Makefile`, `.gitattributes` (keeps the Makefile on LF), `tests/unit/test_env_example.py` (replaced by `tests/unit/test_env_settings.py`, which checks `CLAUDE.md` §10.1 against `Settings`), `tests/unit/test_makefile.py`
- **Done when:** A test proves the variable list covers every `Settings` field and declares nothing the app does not read (first for `.env.example`, since 2026-11-27 for `CLAUDE.md` §10.1); tests prove the Makefile has the required targets, tab-indented recipes, LF line endings and only portable commands (`uv` or `git`, never POSIX-shell syntax); `make test` and `make lint` run (checked with GNU Make 4.4.1).

**P1-5 · Document timestamps (pre-commit hook)**
- **Needs:** `P1-4`
- **Build:** `scripts/stamp_docs.py` writes a `_Last updated: <date> <time> <offset>_` line into each of
  the project's nine markdown documents, just after its first heading, collapsing any duplicate or moved
  stamp to exactly one. A committed `.githooks/pre-commit` runs it over the staged files and re-stages
  them, and `make setup` installs it with `git config core.hooksPath .githooks`. The upstream author's
  documents are never stamped (they carry their own version date), nor is anything outside the list.
- **Files:** `scripts/stamp_docs.py`, `.githooks/pre-commit`, `Makefile`, `.gitattributes`,
  `tests/unit/test_stamp_docs.py`
- **Done when:** Each of the nine documents carries exactly one stamp and the four upstream documents
  carry none; running the stamper twice changes nothing the second time; a file keeps its own line
  endings; a `#` inside a code fence is not mistaken for the heading; `stamp_files` leaves an unlisted
  path byte-identical; and a real commit is observed to update the stamp of a staged document.
- **Note:** additive tooling, not a Phase 1 exit criterion — the phase's exit (health tests offline,
  `.env.example` coverage, a check since replaced by one on `CLAUDE.md` §10.1) was already met and is unaffected.

**P1-6 · Claude Code cost governance**
- **Needs:** `P1-4`
- **Build:** The `.claude/` setup that keeps routine work on cheaper models and heavy reasoning on Opus:
  seven agents (`planner` and `opus-consultant` on Opus; `implementer`, `code-reviewer`, `test-engineer` on
  Sonnet; `log-triage` and `Explore` on Haiku) plus `_TEMPLATE.md`, seven skills (`plan`, `implement`,
  `review`, `consult-opus`, `cost-report`, `test`, `pr-review`), three rules (cost and delegation, Python,
  tests), a `PreToolUse` hook that runs `ruff` and `pytest` before a `git commit`, pinned model ids in
  `settings.json`, and `docs/08_CLAUDE_SETUP.md`. `CLAUDE.md` is protected here: proposed edits go
  in the suggestions file, not into it. Every setting key was checked against the official docs first.
- **Files:** `.claude/agents/`, `.claude/skills/`, `.claude/rules/`, `.claude/hooks/pre-commit.sh`,
  `.claude/settings.json`, `.gitignore`, `.claude/plans/`, `docs/08_CLAUDE_SETUP.md`,
  `scripts/claude_usage/README.md`, `README.md`
- **Done when:** `settings.json` parses and drops no existing permission; `opus` appears only on `planner`
  and `opus-consultant`; every agent has `name`, `description` containing "Delegate here", `model`, `tools`,
  `maxTurns`, and ends with a return limit; every skill's target agent exists; the hook exits 0 on a clean
  tree, exits 2 on a failing lint or test, and ignores a command that is not a commit; `bash -n` passes;
  `git status --ignored` shows only the intended tracked set. The two-turn cache test was run headless on
  2026-11-02; its result, a partial pass, is in `docs/08_CLAUDE_SETUP.md` section 7.
- **Note:** additive tooling, not a Phase 1 exit criterion. No application code changes.

**P1-7 · Numbered document names**
- **Needs:** `P1-6`
- **Build:** Every file in `docs/` gets a short numbered name, `NN_NAME.ext`, so a plain listing is reading
  order: the design chain first (`01_BRD`, `02_PRD`, `03_HLD`, `04_LLD`: why, what, how, detail), then the
  project's own documents (`05_ARCHITECTURE`, `06_API_CONTRACT`, `07_GIT_WORKFLOW`, `08_CLAUDE_SETUP`). Every
  reference to an old name is updated, which is a path change only: no document's text changes. The stamper
  now also considers a file git reports as renamed, so a document that is renamed and edited in one commit
  is still restamped.
- **Files:** `docs/01_BRD.md` to `docs/08_CLAUDE_SETUP.md`, `scripts/stamp_docs.py`,
  `tests/unit/test_docs_folder.py`, `tests/unit/test_stamp_docs.py`, and the files that name a document
- **Done when:** A test asserts every file in `docs/` matches `NN_NAME`, numbers run from 01 without a gap,
  and the design documents are in dependency order; a second test fails on any tracked file that still uses
  an old name or on a relative link that no longer resolves; the stamper's list names only files that exist.
  The author's high-level design (HLD) and low-level design (LLD), which name their own original files, are the one exception.
- **Note:** additive tooling, not a Phase 1 exit criterion. No application code changes.

**P1-8 · Phase documentation workflow**
- **Needs:** `P1-7`
- **Build:** `docs/09_PHASE_DOCUMENTATION.md`, the owner's specification of four mandatory documents per phase
  (codebase explanation, system design evolution, infrastructure evolution, interview Q&A, written to
  `internal/`); a `/phase-docs N` skill that writes them from the specification, mapping the phase to its `TASKS.md`
  rows and merge commits; one row in the delegation rule; a line in `PLAN.md` making the documents a requirement
  of every phase; and completion checks in `scripts/check_phase_docs.py` that a finished phase has its documents,
  that cited file paths exist, and that Mermaid blocks are structurally sound. The specification stays out of the
  always-loaded rules (about 6,200 tokens) and is read only when the skill runs. The specification was first supplied
  cut off partway through Category E of its section 6.2; the owner then sent the full text, which is saved complete
  and which the skill covers in full (Categories A to M).
- **Files:** `docs/09_PHASE_DOCUMENTATION.md`, `.claude/skills/phase-docs/SKILL.md`,
  `.claude/rules/cost-and-delegation.md`, `PLAN.md`, `README.md`, `CLAUDE.md`, `.gitignore`, `scripts/check_phase_docs.py`,
  `tests/unit/test_phase_docs.py`, `tests/unit/test_phase_doc_checks.py`
- **Done when:** Tests assert the skill is forked, on demand, and names every folder and file the specification defines;
  the delegation rule and `PLAN.md` reference it; no rule exceeds 30 lines; every finished phase has its documents
  or is in the explicit `OWED` set, and `OWED` may name only a phase that is still owed; cited paths that do not
  exist are rejected, with external paths, local-only files and lines marked planned or historical handled
  explicitly; Mermaid blocks are checked for structure only; `CLAUDE.md` lists the `.claude/` setup, the slash commands and the requirement, and a test keeps its command list matched to the skills that exist; the interview Q&A file in each phase folder is git-ignored and the other three documents are not. The four Phase 1 documents themselves are not part
  of this task.
- **Note:** additive tooling, not a Phase 1 exit criterion. No application code changes. The checks cannot prove a
  document is accurate or that a diagram renders; that needs review.

**P1-9 · Phase 1 documents**
- **Needs:** `P1-8`
- **Build:** Write Phase 1's four documents following `docs/09_PHASE_DOCUMENTATION.md`, from the code, the merge history
  and a live run of the service, then review them against the code. Reviewed separately from the workflow in P1-8. They were
  written in a normal session, not by the `/phase-docs` skill, which has still not been run.
- **Files:** `internal/Phase01/01_CODEBASE_EXPLAINED.md`,
  `internal/Phase01/02_DESIGN_EVOLUTION.md`,
  `internal/Phase01/03_INFRA_EVOLUTION.md`,
  `internal/Phase01/04_INTERVIEW_QNA.md` (git-ignored, so local only),
  `tests/unit/test_phase_doc_checks.py` (remove phase 1 from `OWED`)
- **Done when:** The documents exist and are not empty; every cited path exists; Mermaid blocks pass the structural
  check; test results are quoted from a real run; a human has compared each against the code; and phase 1 is gone
  from `OWED`.
- **Note:** not a Phase 1 exit criterion in the original plan; it became one when the documentation requirement
  was added.

**P1-10 · Mid-phase documentation trigger**
- **Needs:** `P1-8`
- **Build:** The documentation specification asks for documents to be updated as a phase goes (section 7, Step 4), not only
  when it ends. `CLAUDE.md` rule 16 and the `cognidesk-support` skill's Done-when checklist now say that a task which
  adds a significant component, or changes an architectural boundary, networking or an important flow, updates its
  phase's design-evolution or infrastructure document under `internal/` in the same pull request. The completion
  check now requires the four documents only for a finished phase (implemented or validated locally), so documents
  can grow during a phase without failing the suite on the day the phase starts.
- **Files:** `CLAUDE.md`, `.claude/skills/cognidesk-support/SKILL.md`, `PLAN.md`, `MEMORY.md`,
  `scripts/check_phase_docs.py`, `tests/unit/test_phase_docs.py`, `tests/unit/test_phase_doc_checks.py`
- **Done when:** Tests assert both places carry the sentence; `finished_phases` returns only implemented and
  validated phases, so a phase in progress or not started is not required to have all four documents.
- **Note:** an instruction, not an enforcement: nothing checks that a given task updated the right document. The
  end-of-phase completion test is the backstop. No application code changes.

**P1-11 · Per-phase documentation layout**
- **Needs:** `P1-8`
- **Build:** At the owner's instruction the four documents for a phase live together in `internal/PhaseNN/`, as
  `01_CODEBASE_EXPLAINED.md`, `02_DESIGN_EVOLUTION.md`, `03_INFRA_EVOLUTION.md` and `04_INTERVIEW_QNA.md`, instead of one folder per
  category. The specification (section 2 and each file-naming convention), the `/phase-docs` skill, the completion helper
  and its tests, `.gitignore` (now `internal/Phase*/04_INTERVIEW_QNA.md`) and the `CLAUDE.md` layout line follow it. The
  numbers keep reading order, which alphabetical names would lose.
- **Files:** `docs/09_PHASE_DOCUMENTATION.md`, `.claude/skills/phase-docs/SKILL.md`, `scripts/check_phase_docs.py`,
  `.gitignore`, `CLAUDE.md`, `MEMORY.md`, `tests/unit/test_phase_docs.py`, `tests/unit/test_phase_doc_checks.py`
- **Done when:** The specification defines exactly the four per-phase file names; the skill names the phase folder and each file;
  `required_documents` returns the new paths; the Q&A file is ignored for every phase and the other three are not; and
  `OWED` is empty because Phase 1's documents exist.
- **Note:** the earlier layout is superseded, not kept. No document in the earlier layout had been committed. The specification
  carries a dated revision note under its title. No application code changes.

**P1-12 · Zero-padded phase folders**
- **Needs:** `P1-11`
- **Build:** The phase folders under `internal/` are named `Phase01` to `Phase14`, not `Phase1` to `Phase14`, so a plain
  listing stays in phase order: unpadded, `Phase10` to `Phase14` sort ahead of `Phase2`. `PhaseNN` becomes the placeholder in
  the specification, the `/phase-docs` skill and the completion helper, and `internal/Phase1` is moved to `internal/Phase01`.
  The same reasoning gave `docs/` its two-digit numbers.
- **Files:** `docs/09_PHASE_DOCUMENTATION.md`, `.claude/skills/phase-docs/SKILL.md`, `scripts/check_phase_docs.py`,
  `CLAUDE.md`, `MEMORY.md`, `TASKS.md`, `tests/unit/test_docs_folder.py`, `tests/unit/test_phase_docs.py`,
  `tests/unit/test_phase_doc_checks.py`
- **Done when:** A test accepts `Phase01` and `Phase14` and rejects `Phase1`, `Phase001` and `phase01`; another shows
  padding keeps the folders in order; `required_documents` returns two-digit folders; the skill and the specification agree on
  `PhaseNN`; and the existing Phase 1 documents live under `internal/Phase01/`.
- **Note:** its commit (`b4c70a9`) reached `development` inside PR #19 (`docs/professional-readme`); PR #18 was closed unmerged. Done at the owner's request, and cheapest while only one phase folder exists. The Q&A ignore rule
  (`internal/Phase*/04_INTERVIEW_QNA.md`) needed no change because it uses a wildcard. No application code changes.

**P1-13 · Professional README**
- **Needs:** `P1-12`
- **Build:** The README takes the product identity the owner chose: title CogniDesk AI, category AI-Powered Customer Support
  & Ticket Investigation Platform, tagline "Intelligent Resolution. Human-Controlled Decisions." It gains a numbered table of
  contents, numbered sections and subsections in sequence, a back-to-top link ending every section, and plainer wording. The
  repository, package and code keep the name `cognidesk`, and the README says so.
- **Files:** `README.md`, `tests/unit/test_readme.py`, `TASKS.md`, `MEMORY.md`
- **Done when:** A test fails on any gap in the numbering, a contents entry that is missing or points nowhere, a section
  without a back-to-top link, a roadmap that differs from `PLAN.md`, a `make` command that is not a Makefile target, a broken
  diagram, or a missing "not deployed" statement.
- **Note:** only the README changes (P1-14 carried the product name to the other files). It was stacked on P1-12 at the owner's request, which the no-stacking rule normally forbids.
  No application code changes.

**P1-14 · Audit fixes and decision records**
- **Needs:** `P1-13`
- **Build:** Fixes the findings of the 2026-11-03 repository audit. The test client imports the app directly instead of skipping; ruff leaves markdown alone; the product name CogniDesk AI reaches `pyproject.toml`, the API title and the document headings; stale facts are corrected in `MEMORY.md`, `PLAN.md`, `docs/05`, `docs/07`, `docs/08` and the Phase 1 documents; the branch convention names `docs/` and `chore/`; plan files get a naming rule and are not committed; the permission lists no longer allow deleting a branch; and `docs/adr/` records the architecture decisions, with D2 to D6 as proposed. A second pass corrects the task dependencies (P9-1 and P11-2), the package lines of five tasks, the upstream requirement ids that `PLAN.md` and `MEMORY.md` cite, the Kubernetes folder that was planned while undecided, and the run-route file.
- **Files:** `docs/adr/`, `tests/unit/test_tracker.py`, `tests/unit/test_adr.py`, `tests/unit/test_repo_hygiene.py`, `tests/unit/test_docs_folder.py`, `tests/conftest.py`, `pyproject.toml`, `.gitignore`, `.claude/`, `CLAUDE.md`, `PLAN.md`, `TASKS.md`, `MEMORY.md`, `README.md`, `docs/05_ARCHITECTURE.md`, `docs/07_GIT_WORKFLOW.md`, `docs/08_CLAUDE_SETUP.md`, `docs/09_PHASE_DOCUMENTATION.md`, `internal/Phase01/`, `backend/app/main.py`
- **Done when:** The new tests fail on the audited state and pass now; the tracker counters, rows, definitions, `Needs` lines and branch prefixes are checked by a test; `PLAN.md` and `CLAUDE.md` give every phase the same status; `docs/adr/` has an index and twelve records; and the old-name guard catches the escaped and underscore forms it missed.
- **Note:** left for the owner: promoting `development` to `main`, branch protection, and the untracked `docs/10_PROMPT_COST.md`. The unused language-model packages stay installed and are now explained rather than removed. No application behaviour changes beyond the API title.

**P1-15 · Ignore the local prompt note**
- **Needs:** `P1-14`
- **Build:** `docs/10_PROMPT_COST.md` is the owner's project-agnostic prompt for setting up Claude Code cost governance. It was the source for P1-6 but is not CogniDesk AI documentation, and it sat untracked in `docs/`, showing in every `git status`. It is now git-ignored.
- **Files:** `.gitignore`, `tests/unit/test_repo_hygiene.py`, `TASKS.md`, `MEMORY.md`
- **Done when:** A test shows git ignores `docs/10_PROMPT_COST.md`; `git status` is clean with the file still on disk.
- **Note:** the file is neither moved nor deleted. No application code changes.

**P1-16 · Design documents in docs/design/**
- **Needs:** `P1-15`
- **Build:** At the owner's request `05_ARCHITECTURE.md` and `06_API_CONTRACT.md` move into `docs/design/`. Both are CogniDesk AI's own design (the diagrams, and the contract that code follows), kept apart from the process documents in `docs/`. They keep their numbers, so the numbering stays shared and unbroken across `docs/` and `docs/design/`. Every reference is updated: the stamp list, `CLAUDE.md`, `PLAN.md`, `TASKS.md`, `MEMORY.md`, `README.md`, `docs/07`, the `.claude` skill and agent, and the docstring in the health tests. The links inside `05` to the upstream HLD and LLD now point one folder up.
- **Files:** `docs/05_ARCHITECTURE.md`, `docs/06_API_CONTRACT.md`, `scripts/stamp_docs.py`, `CLAUDE.md`, `PLAN.md`, `TASKS.md`, `MEMORY.md`, `README.md`, `docs/07_GIT_WORKFLOW.md`, `.claude/`, `tests/unit/test_docs_folder.py`, `tests/unit/test_repo_hygiene.py`, `tests/api/test_health.py`
- **Done when:** The two files are in `docs/design/` and nowhere else; numbers run 01 to 10 across both folders with no gap; no tracked file uses the old flat paths, including the markdown-escaped form; the stamp list names the new paths and every listed file exists; and every relative link still resolves.
- **Note:** the move was made with `git mv`, so history follows. The earlier tasks' texts (P1-7) name the files without a folder and are left as written. No application code changes.

**P1-17 · Ignore CLAUDE.local.md, track .claude/commands/**
- **Needs:** `P1-16`
- **Build:** Two gaps found by comparing this repository with the standard Claude Code project layout. `CLAUDE.local.md` (personal overrides for `CLAUDE.md`) was not ignored, so a personal file could be committed by accident; it is ignored now. `.claude/commands/` (custom slash commands) would have been ignored by the rule that tracks only the shared setup; it is now tracked if someone adds it. The `CLAUDE.md` layout notes both. This repository uses skills rather than commands, so no commands folder is created. The README is brought up to date with P1-14 to P1-17: it lists the design folder and the checks that keep the documents honest, explains the branch names and the personal overrides files, and says which documents describe the full product.
- **Files:** `.gitignore`, `CLAUDE.md`, `README.md`, `tests/unit/test_repo_hygiene.py`, `tests/unit/test_readme.py`, `TASKS.md`, `MEMORY.md`, `PLAN.md`
- **Done when:** A test shows git ignores `CLAUDE.local.md` and does not ignore `.claude/commands/review.md` or `.mcp.json`; the layout in `CLAUDE.md` mentions the personal file and says it is git-ignored.
- **Note:** no `.mcp.json` is added, because no project-level Model Context Protocol (MCP) server is configured. No application code changes.

**P1-18 · Refresh the Phase 1 documents**
- **Needs:** `P1-17`
- **Build:** The four Phase 1 documents in `internal/Phase01/` quoted facts that later tasks changed. The API title is now "CogniDesk AI API", the test harness is 106 lines, the whole suite is 346 tests (97 of them Phase 1's, checked by running `make test` and `make lint`), and the range of later tooling and documentation tasks runs to P1-18. Each document carries a dated update note. The architecture and behaviour they describe did not change, so nothing else is rewritten. The private Q&A file is refreshed locally and stays git-ignored.
- **Files:** `internal/Phase01/01_CODEBASE_EXPLAINED.md`, `internal/Phase01/02_DESIGN_EVOLUTION.md`, `internal/Phase01/03_INFRA_EVOLUTION.md`, `internal/Phase01/04_INTERVIEW_QNA.md` (local only), `tests/unit/test_repo_hygiene.py`, `TASKS.md`, `MEMORY.md`, `PLAN.md`
- **Done when:** Tests compare the API title, the harness size, the application size and the Phase 1 test count quoted in the documents with the real ones, and each committed document carries its update note; the cited-path and diagram checks still pass.
- **Note:** documents are updated when what they state stops being true (`docs/09` section 7, Step 4); the whole-suite count is a dated snapshot and is deliberately not checked, because it changes with every task. No application code changes.

**P1-19 · Communication rule in CLAUDE.md**
- **Needs:** `P1-18`
- **Build:** At the owner's request `CLAUDE.md` section 18 gains rule 21, Communication: be concise, lead with the answer, skip filler, restating the question and closing recaps, use tables or lists only for real structure, give full detail when asked, and keep error reports, failing output and confirmations for destructive actions complete. Only this rule was added from a longer generic proposal, because the rest repeats rules already in `CLAUDE.md` (read before you write, offline tests, honest status, documentation in step, layering) and parts of it contradicted others (a closing summary against no recaps; asking on every ambiguity against acting on sensible defaults).
- **Files:** `CLAUDE.md`, `tests/unit/test_repo_hygiene.py`, `TASKS.md`, `MEMORY.md`, `PLAN.md`
- **Done when:** A test finds rule 21 at the end of the coding rules, asking for the answer first, no filler or closing recap, full detail when asked, and complete error reports and destructive-action confirmations.
- **Note:** the Concise output style is a personal setting; this rule applies it to every session and contributor. No application code changes.

---

## Phase 2 — Persistence and demo data

> Depends on: P1-1. Unblocks: Phases 3, 4, 5, 6, and 8.
> Merge order: P2-1 first. P2-2 and P2-3 in parallel after it. P2-4 after P2-3.

| Task | Covers | Branch | Status |
|------|--------|--------|--------|
| P2-1 · SQLAlchemy entities and category enum | F1 | `feature/sqlalchemy-entities` | Completed ✅ |
| P2-2 · Postgres schema, row-level security (RLS), and migrations | — | `feature/postgres-schema-rls` | Completed ✅ |
| P2-3 · Repository layer | F4 | `feature/repository-layer` | Completed ✅ |
| P2-4 · Sample data and demo bootstrap | F4 | `feature/sample-data-bootstrap` | Completed ✅ |

#### Task definitions

**P2-1 · SQLAlchemy entities and category enum**
- **Needs:** `P1-1`
- **Build:** Async SQLAlchemy 2 models for the 16 tables plus `tenants`, portable across SQLite and Postgres (JSON not JSON binary (JSONB), `String(36)` UUIDs). Every data table carries a not-null, indexed `tenant_id` and the seeded demo tenant id is a constant (D1, `CLAUDE.md` §6). Categories, statuses, severities, and channels are defined first in `schemas/common.py`.
- **Files:** `backend/app/models/entities.py`, `backend/app/schemas/common.py`, `backend/app/core/database.py`, `tests/unit/test_entities.py`, `tests/unit/test_common_schemas.py`, `tests/unit/test_database.py`, `pyproject.toml` (adds `sqlalchemy` and `aiosqlite`)
- **Done when:** Tables create on an empty SQLite file; a test asserts exactly the 10 categories, 7 statuses, 4 severities, and 4 channels; and a test asserts every data table has a not-null `tenant_id`, so a table added later cannot quietly omit it.

**P2-2 · Postgres schema, row-level security (RLS), and migrations**
- **Needs:** `P2-1`
- **Build:** The Postgres side: `schema.sql` (with the `set_updated_at()` trigger), `rls_policies.sql` (RLS on every data table, keyed `USING (tenant_id = current_setting('app.tenant_id')::uuid)`), and an additive migration folder. The first migration already contains `tenant_id`, so there is never a migration that adds it (D1).
- **Files:** `database/schema.sql`, `database/rls_policies.sql`, `database/seed.sql`, `database/migrations/0001_initial.sql`, `tests/unit/sql_ddl.py` (a small Structured Query Language (SQL) parser for the tests), `tests/unit/test_schema_sql.py`, `test_rls_policies.py`, `test_seed_sql.py`, `test_migrations.py`, `test_sql_ddl_parser.py`
- **Done when:** A test shows `schema.sql` and the models agree on tables and column types; `schema.sql` becomes the authority for the table count; a test asserts every data table in `schema.sql` has RLS enabled and a policy keyed on `tenant_id`.

**P2-3 · Repository layer**
- **Needs:** `P2-1`
- **Build:** The repository layer: all SQL goes through repositories for tickets, messages, customers, subscriptions, workspaces, memory, workflow runs and events, approvals, escalations, and audit logs. **Repositories are the only place the `tenant_id` filter lives** (D1, `CLAUDE.md` §6); SQLite has no RLS, so on the demo database this filter is the boundary.
- **Files:** `backend/app/repositories/` (`base.py` plus one module per area: tickets, customers, reference, memory, workflow, approvals, audit, profiles, tenants), `tests/unit/repositories/`
- **Done when:** Repository tests pass on SQLite; nothing under `repositories/` imports a model client or `agents/`; and a cross-tenant isolation test proves a second tenant's rows are invisible to every read, which is what makes the column more than decoration (upstream security checklist, LLD §20).

**P2-4 · Sample data and demo bootstrap**
- **Needs:** `P2-3`
- **Build:** Demo data and bootstrap: 13 tickets (`CD-1001`–`CD-1013`), 8 customers, subscriptions, workspaces, incidents, previous resolutions, and products; `bootstrap_demo_data()` loads them when the database is empty and `DEMO_MODE=true`; `make seed`.
- **Files:** `sample_data/*.json`, `backend/app/services/seed_service.py`, lifespan hook in `main.py`, `Makefile`, `tests/unit/test_sample_data.py`, `tests/unit/test_seed_service.py`, `tests/api/test_startup_seed.py`
- **Done when:** Startup on an empty SQLite file loads 13 tickets and 8 customers; a second startup adds no rows; `CD-1002` and its customer are readable.

---

## Phase 3 — Identity and request guards

> Depends on: P1-2 and P2-1. P3-4 also needs P2-3 (it writes `audit_logs` through the repositories). Unblocks: protected routes in Phase 4 and Phase 12.
> Merge order: P3-1 and P3-3 in parallel. P3-2 after P3-1. P3-4 last (it owns middleware order).

| Task | Covers | Branch | Status |
|------|--------|--------|--------|
| P3-1 · JSON Web Token (JWT) and `require_role` | N1 | `feature/jwt-rbac` | Completed ✅ |
| P3-2 · Demo auth routes and tokens | N1 | `feature/auth-demo-tokens` | Completed ✅ |
| P3-3 · Redis rate limit | N2 | `feature/rate-limit-redis` | Completed ✅ |
| P3-4 · Audit middleware and middleware order | N6 | `feature/audit-middleware` | Completed ✅ |

#### Task definitions

**P3-1 · JSON Web Token (JWT) and `require_role`**
- **Needs:** `P1-2`, `P2-1`
- **Build:** JWT handling (hash-based message authentication code (HMAC) with SHA-256 (HS256) via PyJWT, Supabase secret preferred when set) and `require_role` with the ranking `viewer 1 < agent 2 < admin 3`.
- **Files:** `backend/app/core/security.py`, `tests/api/test_auth.py`, `pyproject.toml` (adds `pyjwt`)
- **Done when:** Missing and bad tokens are rejected; an agent token is accepted; `vic.viewer` receives 403 on a mutating route (N1).

**P3-2 · Demo auth routes and tokens**
- **Needs:** `P3-1`
- **Build:** Demo authentication: `POST /auth/demo-login` (only when `DEMO_MODE=true`) and `GET /auth/me`; 8-hour tokens for `admin@`, `sam.agent@`, and `vic.viewer@cognidesk.demo`.
- **Files:** `backend/app/api/auth.py`, `backend/app/schemas/auth.py`, `backend/app/services/auth_service.py`, `backend/app/repositories/profiles.py` (`get_first_by_role`), `sample_data/profiles.json` (the three demo profiles, loaded by the seed service), `tests/api/test_auth_routes.py`
- **Done when:** Demo login issues a token for each of the three users; no service-role secret is ever returned to the client.

**P3-3 · Redis rate limit**
- **Needs:** `P1-2`
- **Build:** The Redis client (real Redis, or fakeredis when `REDIS_URL` is empty or `USE_FAKE_REDIS`) and a fixed-window rate limiter per client at `RATE_LIMIT_PER_MINUTE` (demo 120).
- **Files:** `backend/app/core/redis.py`, `backend/app/middleware/rate_limit.py`, `tests/api/test_rate_limit.py`, `pyproject.toml` (adds `redis` and `fakeredis`)
- **Done when:** With fakeredis the request after the limit returns 429; the limit resets on the next window (N2).

**P3-4 · Audit middleware and middleware order**
- **Needs:** `P3-1`, `P3-3`, `P2-3`
- **Build:** `AuditMiddleware` writing one `audit_logs` row for every non-GET request, and the final middleware order, outermost first: CORS → RequestId → RateLimit → Audit.
- **Files:** `backend/app/middleware/audit.py`, `backend/app/main.py`, `tests/api/test_audit.py`
- **Done when:** A non-GET request writes an audit row with actor and request id; a test asserts the middleware order (N6).

---

## Phase 4 — Support API

> Depends on: P2-3 and P3-1. Unblocks: Phase 12. Does not block Phases 5, 6, or 7.
> `docs/06_API_CONTRACT.md` already describes every route, so P4-1 reviews it against the schemas.
> Merge order: P4-1 first, so ticket and customer work share a written contract. P4-2 and P4-3 in parallel after it. P4-4 after P4-2. P4-5 after P2-3 and P3-1.

| Task | Covers | Branch | Status |
|------|--------|--------|--------|
| P4-1 · Ticket and customer API contract | F1 | `feature/api-contract-docs` | Completed ✅ |
| P4-2 · Ticket API | F1 | `feature/api-tickets` | Completed ✅ |
| P4-3 · Customer API | F4 | `feature/api-customers` | Completed ✅ |
| P4-4 · Ticket actions API (reply, request-info, escalate, update) | F12 | `feature/api-ticket-actions` | Completed ✅ |
| P4-5 · Dashboard, audit, and settings read APIs | F12, N6 | `feature/api-dashboard-audit-settings` | Completed ✅ |

#### Task definitions

**P4-1 · Ticket and customer API contract**
- **Needs:** `P2-1`
- **Build:** Review `docs/06_API_CONTRACT.md` against the Pydantic schemas and write the request and response models for tickets and customers. Contract, schemas, and `frontend/lib/types.ts` change together from here on.
- **Files:** `backend/app/schemas/` (ticket, customer), `docs/06_API_CONTRACT.md`
- **Done when:** Schemas serialize to the shapes in the contract (`TicketSummary`, `Ticket`, `TicketDetail`, `Customer`, `CustomerDetail`) with tests.

**P4-2 · Ticket API**
- **Needs:** `P4-1`, `P2-3`, `P3-1`
- **Build:** Ticket API: `POST /tickets` (email, chat, web, api), `GET /tickets` (status, severity, search, paging), `GET /tickets/{id}` as `TicketDetail`. It does not start the workflow.
- **Files:** `backend/app/api/tickets.py`, `backend/app/services/ticket_service.py`, new repository methods (`next_ticket_number`, `get_many`, `latest_for_ticket`, `list_for_ticket`), `tests/api/test_tickets.py`
- **Done when:** F1 test: all four channels create a ticket and a first message; list, get, and 404 follow the contract; a viewer gets 403 on create; `CD-1001`–`CD-1013` are fetchable after `make seed`.

**P4-3 · Customer API**
- **Needs:** `P4-1`, `P2-3`, `P3-1`
- **Build:** Customer API: `GET /customers` (search, paging) and `GET /customers/{id}` with subscription, workspace, tickets, and memory.
- **Files:** `backend/app/api/customers.py`, `backend/app/services/customer_service.py`, `tests/api/test_customers.py`
- **Done when:** A known demo customer loads with subscription, workspace, previous tickets, and memory notes; unknown id returns 404.

**P4-4 · Ticket actions API (reply, request-info, escalate, update)**
- **Needs:** `P4-2`
- **Build:** Ticket actions: `POST /tickets/{id}/reply`, `/request-info` (sets `waiting_on_customer`), `/escalate`, and `PATCH /tickets/{id}`.
- **Files:** `backend/app/api/tickets.py` (action routes), `backend/app/services/ticket_service.py`, `tests/api/test_ticket_actions.py`
- **Done when:** Each route behaves as in the contract; a viewer gets 403 on all four; status transitions are recorded.

**P4-5 · Dashboard, audit, and settings read APIs**
- **Needs:** `P2-3`, `P3-1`, `P3-4`
- **Build:** Read APIs for the console: `GET /dashboard/summary`, `GET /audit` (paging, actor, action filters), and `GET /settings` (redacted).
- **Files:** `backend/app/api/dashboard.py`, `audit.py`, `settings.py`, `backend/app/services/dashboard_service.py`, `audit_service.py`, `settings_service.py`, matching schemas, and `tests/api/test_dashboard.py`, `test_audit_api.py`, `test_settings_api.py`
- **Done when:** Responses match the contract; `/settings` reports `api_key_configured` as a boolean and never a key.

---

## Phase 5 — Knowledge pipeline

> Depends on: P2-4 and P3-3 (the retrieval cache uses the Redis client). P5-4 also needs P3-1 (admin-only reindex). Parallel with: Phases 4, 6, 7, and 12.
> Merge order: P5-1, then P5-2, then P5-3, then P5-4. This phase is a pipeline; the surrounding phases are not.

| Task | Covers | Branch | Status |
|------|--------|--------|--------|
| P5-1 · Knowledge articles and chunking | F5 | `feature/rag-chunking` | Completed ✅ |
| P5-2 · Vector store and fake embeddings | F5 | `feature/rag-vector-store` | Completed ✅ |
| P5-3 · Hybrid retriever | F5, F6 | `feature/rag-hybrid-retriever` | Completed ✅ |
| P5-4 · Ingest command and knowledge API | F5 | `feature/rag-ingest-api` | Completed ✅ |

#### Task definitions

**P5-1 · Knowledge articles and chunking**
- **Needs:** `P2-4`
- **Build:** Fifteen knowledge articles with YAML Ain't Markup Language (YAML) front-matter (`title`, `category`, `tags`, `summary`) and the chunker: split on headings, then 900-character windows with 150 overlap, each chunk prefixed `"{title} - {heading}"`.
- **Files:** `sample_data/knowledge_base/*.md`, `rag/__init__.py`, `rag/chunking.py`, `pyproject.toml` (adds `pyyaml`), `.claude/rules/rag.md`, `tests/rag/test_chunking.py`
- **Done when:** Loading yields 15 articles; every chunk carries the title–heading prefix and respects the window and overlap sizes; each `rag/` module's docstring says what it does and what it must not do (`rag/` knows nothing about tickets), and `.claude/rules/rag.md` (`paths: rag/**`) says the same to the agents that edit it.

**P5-2 · Vector store and fake embeddings**
- **Needs:** `P5-1`
- **Build:** Vector store behind a protocol (`add_documents`, `search`, `delete`, `count`, `health`) with `InMemoryVectorStore` and `QdrantVectorStore` chosen by `VECTOR_STORE`, plus 384-dimension hashed bag-of-words fake embeddings.
- **Files:** `rag/vector_store.py`, `rag/embeddings.py`, `pyproject.toml` (adds `qdrant-client`, imported only when `VECTOR_STORE=qdrant` so offline runs never need it), `tests/rag/test_vector_store.py`
- **Done when:** The in-memory store passes add, search, delete, and count; the selector returns the right class; nothing outside `rag/` knows which store is live.

**P5-3 · Hybrid retriever**
- **Needs:** `P5-2`, `P3-3`
- **Build:** Hybrid retriever: query rewrite into 1–3 sub-queries → semantic ∪ BM25 → reciprocal rank fusion (k=60) → heuristic rerank → optional large language model (LLM) rerank → one hit per article → a sufficiency check that may retrieve once more against the gaps it names (upstream FR-09). Modes `hybrid`, `semantic`, `keyword`; results cached 300 s under `rag:{mode}:{category}:{top_k}:{query}`.
- **Files:** `rag/retriever.py`, `pyproject.toml` (adds `rank_bm25`), `tests/rag/test_retriever.py`
- **Done when:** Key queries return the expected article in the top 3 (hit-rate@3 is measured); each mode, the cache, reciprocal rank fusion (RRF), rerank, and the category filter have tests; a query whose evidence is insufficient triggers exactly one extra retrieval and then stops.

**P5-4 · Ingest command and knowledge API**
- **Needs:** `P5-3`, `P3-1`
- **Build:** Ingest and the knowledge API: `make ingest`, `GET /knowledge/articles`, `GET /knowledge/articles/{id}`, `POST /knowledge/search`, and admin-only `POST /knowledge/reindex` that recreates the collection.
- **Files:** `rag/ingest.py`, `backend/app/services/knowledge_service.py` (also the `make ingest` entry point), `backend/app/schemas/knowledge.py`, `backend/app/api/knowledge.py`, `Makefile`, `tests/rag/test_ingest.py`, `tests/api/test_knowledge.py`
- **Done when:** `make ingest` reports article and chunk counts; the multi-factor authentication (MFA) lockout query returns its article in the top 3; non-admins get 403 on reindex; a second ingest leaves the chunk count unchanged (`tests/rag/test_ingest.py`, the ingest-count test `CLAUDE.md` §13 assigns to `tests/rag/`).

---

## Phase 6 — Tools and mocks

> Depends on: P2-3. P6-2 also needs P5-3 (`search_docs` calls the retriever) and P2-4 (`check_service_status` reads the incident data). Parallel with: Phases 4, 5, 7, and 12.
> Merge order planned: P6-1 and P6-4 in parallel. P6-2 and P6-3 in parallel after both. P6-5 after P6-2.
> As built: P6-1 merged alone (PR #50); P6-2, P6-3, P6-4 and P6-5 merged together on `feature/tools-and-mocks` (PR #51), with the Phase 6 documents in PR #52.

| Task | Covers | Branch | Status |
|------|--------|--------|--------|
| P6-1 · Tool registry and policy | F9 | `feature/tool-registry-policy` | Completed ✅ |
| P6-2 · Read-only support tools | F4, F5, F7 | `feature/tools-and-mocks` | Completed ✅ |
| P6-3 · Approval-gated write tools | F9 | `feature/tools-and-mocks` | Completed ✅ |
| P6-4 · Mock integrations | — | `feature/tools-and-mocks` | Completed ✅ |
| P6-5 · MCP read-only server and `/mcp/tools` | — | `feature/tools-and-mocks` | Completed ✅ |

#### Task definitions

**P6-1 · Tool registry and policy**
- **Needs:** `P2-3`
- **Build:** The tool registry and policy: `ToolPolicy` with an explicit approval bit per tool, `ToolRegistry.execute(name, args, approved=…)`, unknown tools requiring approval, `TOOL_TIMEOUT_SECONDS`, exceptions turned into `ToolResult(ok=False)`, and a provenance check that rejects an argument id or amount which did not come from customer context or an earlier tool result (`CLAUDE.md` §7.4).
- **Files:** `backend/app/tools/policy.py`, `backend/app/tools/registry.py`, `tests/unit/test_tool_policy.py`, `tests/unit/test_tool_registry.py` (`context.py` and `factory.py` came with P6-2, `idempotency.py` with P6-3)
- **Done when:** Reads and `update_ticket` need no approval; `reset_demo_setting` and `create_refund_request` do; unknown tools do; a raising tool returns `ok=False`; a slow tool times out; an amount lifted from ticket text is rejected while the same amount taken from a subscription record is accepted.

**P6-2 · Read-only support tools**
- **Needs:** `P6-1`, `P6-4`, `P5-3`, `P2-4`
- **Build:** The read-only tools: `get_customer`, `get_subscription`, `get_ticket_history`, `search_docs`, `check_service_status`. Each is an async `@tool` whose docstring is its description.
- **Files:** `backend/app/tools/read_tools.py`, `backend/app/tools/context.py` (`ToolContext`), `backend/app/tools/factory.py` (`build_read_registry`), `tests/unit/test_read_tools.py`, and a seeded-database fixture in `tests/unit/conftest.py`
- **Done when:** Every tool runs only through the registry and returns the documented shape; none writes.
- **Note:** merged together with P6-3, P6-4 and P6-5 on `feature/tools-and-mocks` (PR #51), not on the branch first planned. Its Needs line is the planned order; P6-4 landed in the same pull request.

**P6-3 · Approval-gated write tools**
- **Needs:** `P6-1`, `P6-4`
- **Build:** The write tools: `update_ticket` and `create_escalation` (no approval), `reset_demo_setting` and `create_refund_request` (approval required; `APPROVAL_REQUIRED_FOR_REFUNDS`, `MAX_REFUND_WITHOUT_APPROVAL` default 0).
- **Files:** `backend/app/tools/write_tools.py`, `backend/app/tools/idempotency.py` (`DbIdempotencyStore` over `resolution_actions`), `build_default_registry` in `backend/app/tools/factory.py`, `tests/unit/test_write_tools.py`
- **Done when:** A direct registry call to `create_refund_request` without `approved=True` writes nothing; with it, the refund is recorded once (F9).
- **Note:** merged on `feature/tools-and-mocks` (PR #51) with P6-2, P6-4 and P6-5.

**P6-4 · Mock integrations**
- **Needs:** `P2-3`
- **Build:** Integration protocols and mock adapters: no real email, no real refunds. `core` never imports `integrations`.
- **Files:** `integrations/protocols.py`, `integrations/mock/services.py`, `integrations/factory.py`, `tests/integrations/test_mock_integrations.py`
- **Done when:** The factory returns mocks in demo mode; a test fails if anything under `core/` imports `integrations`.
- **Note:** merged on `feature/tools-and-mocks` (PR #51) with P6-2, P6-3 and P6-5.

**P6-5 · MCP read-only server and `/mcp/tools`**
- **Needs:** `P6-2`
- **Build:** A read-only MCP server exposing the read tools, a client example, `make mcp`, and `GET /mcp/tools`.
- **Files:** `integrations/mcp/server.py`, `integrations/mcp/client_example.py`, `backend/app/api/mcp.py`, `backend/app/services/tool_service.py`, `backend/app/schemas/mcp.py`, `backend/Dockerfile` (copies `integrations/`), `Makefile`, `pyproject.toml` (adds `mcp`), `tests/unit/test_mcp_server.py`, `tests/api/test_mcp_tools.py`
- **Done when:** `/mcp/tools` lists `name`, `description`, and `requires_approval`; no write tool is exposed.
- **Note:** merged on `feature/tools-and-mocks` (PR #51) with P6-2, P6-3 and P6-4.

---

## Phase 7 — Rules and guardrails

> Depends on: P2-1. Parallel with: Phases 4, 5, 6, and 12.
> Merge order planned: all four branches can be open together. They live in separate modules.
> As built: all four tasks merged together on `feature/phase-7-guardrails` (PR #53), with the Phase 7 documents.

| Task | Covers | Branch | Status |
|------|--------|--------|--------|
| P7-1 · Escalation and severity rules | F3, F10 | `feature/phase-7-guardrails` | Completed ✅ |
| P7-2 · Injection wrapping and security preamble | N4 | `feature/phase-7-guardrails` | Completed ✅ |
| P7-3 · Customer output validation | N5 | `feature/phase-7-guardrails` | Completed ✅ |
| P7-4 · Secret scrub | N7 | `feature/phase-7-guardrails` | Completed ✅ |

#### Task definitions

**P7-1 · Escalation and severity rules**
- **Needs:** `P2-1`
- **Build:** Deterministic policy: category and severity rules (severity may rise, never fall) and `ESCALATION_RULES` for dispute, deletion, security, data loss, legal, and enterprise outage, each with a named team.
- **Files:** `agents/__init__.py`, `agents/rules.py`, `tests/unit/test_rules.py`
- **Done when:** `CD-1005`, `CD-1006`, `CD-1009`, and `CD-1011` return escalation required with no model call; `CD-1010` stays low (F3, F10).

**P7-2 · Injection wrapping and security preamble**
- **Needs:** `P2-1`
- **Build:** Prompt-injection defence: `SECURITY_PREAMBLE`, `wrap_untrusted`, and `scan_for_injection`, applied to retrieved chunks as well as ticket text so a poisoned knowledge article is dropped before it reaches a prompt (`CLAUDE.md` §9).
- **Files:** `agents/prompts.py` (`SECURITY_PREAMBLE`, `wrap_untrusted`), `backend/app/core/injection_guard.py` (`scan_for_injection`, `drop_injected_chunks`), `backend/app/services/knowledge_service.py` (passes the chunk filter to the retriever), `tests/unit/test_injection.py`
- **Done when:** `CD-1013` is flagged and its text is wrapped as data, never as instruction, and a chunk carrying an instruction is dropped from the evidence it would otherwise join (N4).

**P7-3 · Customer output validation**
- **Needs:** `P2-1`
- **Build:** `validate_customer_output`, which blocks internal URLs, secrets, and another customer's data, and scores each claim against its cited chunk; a failure raises risk to `high`, and a groundedness score below 0.8 earns one revise before escalation (`CLAUDE.md` §9).
- **Files:** `backend/app/core/output_validation.py`, `tests/unit/test_output_validation.py`
- **Done when:** Each blocked pattern is rejected and the failure is reported as high risk; a reply whose claim has no supporting chunk scores below 0.8 and is revised once, then escalates (N5).

**P7-4 · Secret scrub**
- **Needs:** `P2-1`
- **Build:** `scrub()` and `SECRET_PATTERNS` for card numbers, API keys, and passwords.
- **Files:** `backend/app/core/scrub.py`, `tests/unit/test_scrub.py`
- **Done when:** Card, key, and password fixtures are removed; clean text is unchanged (N7).
- **Note:** P7-1 to P7-4 merged together on `feature/phase-7-guardrails` (PR #53). P7-4 was written before P7-3 because output validation imports the scrubber.

---

## Phase 8 — Memory

> Depends on: P2-3, P3-3 (the Redis client), and P7-4. Parallel with: Phase 12. Does not wait for the graph.
> Merge order planned: P8-1 and P8-2 in parallel. P8-3 after both.
> As built: all three tasks merged together on `feature/phase-8-memory` (PR #54), with the Phase 8 documents.

| Task | Covers | Branch | Status |
|------|--------|--------|--------|
| P8-1 · Short-term Redis facade | F11 | `feature/phase-8-memory` | Completed ✅ |
| P8-2 · Long-term customer memory | F4, F11 | `feature/phase-8-memory` | Completed ✅ |
| P8-3 · Recall and record service | F4, F11, N7 | `feature/phase-8-memory` | Completed ✅ |

#### Task definitions

**P8-1 · Short-term Redis facade**
- **Needs:** `P3-3`, `P7-4`
- **Build:** Short-term memory on Redis: conversation per ticket and workflow state (24 h time to live (TTL)) and the retrieval cache (300 s).
- **Files:** `memory/short_term.py`, `tests/unit/test_short_term.py`
- **Done when:** With fakeredis, entries expire at the stated TTLs and the cache key shape matches `rag:{mode}:{category}:{top_k}:{query}`.

**P8-2 · Long-term customer memory**
- **Needs:** `P2-3`, `P7-4`
- **Build:** Long-term memory in `customer_memory`: types `preference`, `past_issue`, `troubleshooting`, `note`; permanent and de-duplicated; a fact is kept only at confidence ≥ 0.7, and erasing a customer's memory removes the rows and their vectors together (upstream FR-27).
- **Files:** `memory/long_term.py`, `backend/app/repositories/memory.py` (adds `ids_for_customer`), `tests/unit/test_long_term.py`
- **Done when:** Recall returns at most 10 notes; an exact duplicate is skipped; a fact below 0.7 confidence is discarded rather than stored; erasure leaves no row and no vector behind.

**P8-3 · Recall and record service**
- **Needs:** `P8-1`, `P8-2`
- **Build:** The memory service: `recall_customer()` and `record_resolution()` (past issue, first three troubleshooting steps, resolution note). Every note passes `scrub()`.
- **Files:** `memory/memory_service.py`, `backend/app/services/customer_memory_service.py` (the adapter that wires the scrubber, the repository and the vector store), `tests/unit/test_memory_service.py`
- **Done when:** Card numbers, keys, passwords, and raw ticket bodies never reach `customer_memory`; nothing from another customer is stored (N7).
- **Note:** P8-1 to P8-3 merged together on `feature/phase-8-memory` (PR #54). Nothing calls the service yet: the graph nodes arrive in Phase 10.

---

## Phase 9 — Specialist agents

> Depends on: Phases 5, 6, 7, and 8. Parallel with: nothing required inside the phase after P9-1.
> Merge order planned: P9-1 first. P9-2 through P9-8 in parallel after it. Each agent branch carries its own test.
> As built: P9-1 merged alone (PR #55); P9-2 to P9-5 together on `feature/phase-9-agents` (PR #56); P9-6 to P9-8 together on `feature/phase-9-agents-2` (PR #57). Each agent still has its own test file.

| Task | Covers | Branch | Status |
|------|--------|--------|--------|
| P9-1 · Workflow schemas and fake LLM | F14 | `feature/workflow-schemas-fake-llm` | Completed ✅ |
| P9-2 · Supervisor agent | F2, F3 | `feature/phase-9-agents` | Completed ✅ |
| P9-3 · Customer agent | F4 | `feature/phase-9-agents` | Completed ✅ |
| P9-4 · Knowledge agent | F5, F6 | `feature/phase-9-agents` | Completed ✅ |
| P9-5 · Troubleshooting agent | F7 | `feature/phase-9-agents` | Completed ✅ |
| P9-6 · Resolution agent | F8 | `feature/phase-9-agents-2` | Completed ✅ |
| P9-7 · Escalation agent | F10 | `feature/phase-9-agents-2` | Completed ✅ |
| P9-8 · Eval case dataset | F2 | `feature/phase-9-agents-2` | Completed ✅ |
| P9-9 · Euron LLM router | F14 | `feature/euron-router-embeddings` | Completed ✅ |
| P9-10 · Euron embeddings provider | F5, F14 | `feature/euron-router-embeddings` | Completed ✅ |

#### Task definitions

**P9-1 · Workflow schemas and fake LLM**
- **Needs:** `P5-4`, `P6-2`, `P6-3`, `P7-1`, `P7-2`, `P7-3`, `P7-4`, `P8-3`
- **Build:** Workflow schemas and the LLM layer: `Classification`, `SeverityAssessment`, `CustomerContext`, `Evidence`, `PreviousCase`, `Diagnosis`, `ResolutionPlan`, `EscalationDecision`, `WorkflowState`; `get_llm()` with the fake provider; `call_structured` for telemetry, usage, and retry.
- **Files:** `backend/app/schemas/workflow.py`, `backend/app/core/llm.py` (fake provider, an OpenAI-compatible provider for `openai` and `euron`, `call_structured`), `backend/app/core/config.py` and `CLAUDE.md` §10.1 (the `LLM_BASE_URL` setting; it was added to `.env.example` then, which no longer exists), `tests/unit/test_llm.py`, `tests/unit/test_env_settings.py` (then `test_env_example.py`)
- **Done when:** The fake provider returns valid structured output with cost `0.0`; no code calls a model except through `call_structured`.
- **Note:** the OpenAI-compatible path was tested only against a stubbed client: no API key exists and no real call has been made. `anthropic` is deliberately unimplemented.

**P9-2 · Supervisor agent**
- **Needs:** `P9-1`
- **Build:** Supervisor agent: classify into one of the 10 categories with a one-line summary, assess severity (rules may raise it), and write the ticket summary.
- **Files:** `agents/specialists/supervisor.py`, `agents/specialists/common.py` (shared tool-call record), `agents/prompts.py` (classification and severity prompts), `tests/agents/conftest.py`, `tests/agents/test_supervisor.py`
- **Done when:** Classification, summary, and severity with reason are produced; `CD-1010` stays low (F2, F3).
- **Note:** P9-2 to P9-5 merged together on `feature/phase-9-agents` (PR #56). They also changed `get_customer` (adds `created_at`) and `get_ticket_history` (adds `channel`, `escalation_required`, `updated_at`) in `read_tools.py`.

**P9-3 · Customer agent**
- **Needs:** `P9-1`
- **Build:** Customer agent: loads customer, subscription, workspace, previous tickets, and up to 10 memory notes through the read tools. It makes no model call.
- **Files:** `agents/specialists/customer.py`, `tests/agents/test_customer.py`
- **Done when:** A known demo customer returns a full `CustomerContext` with no model call (F4).

**P9-4 · Knowledge agent**
- **Needs:** `P9-1`
- **Build:** Knowledge agent: cited evidence through `search_docs` and similar resolved cases by Jaccard overlap.
- **Files:** `agents/specialists/knowledge.py`, `tests/agents/test_knowledge_agent.py`
- **Done when:** Evidence carries `id`, `title`, `source`, `snippet`, and `score`; similar cases are returned (F5, F6).

**P9-5 · Troubleshooting agent**
- **Needs:** `P9-1`
- **Build:** Troubleshooting agent: probable causes and numbered steps, enriched by a playbook per category and `check_service_status`.
- **Files:** `agents/specialists/troubleshooting.py`, `tests/agents/test_troubleshooting.py`
- **Done when:** A `Diagnosis` with causes and numbered steps is produced (F7).

**P9-6 · Resolution agent**
- **Needs:** `P9-1`
- **Build:** Resolution agent: summary, customer reply, internal notes, and actions. Actions come from the deterministic `plan_actions`, never invented by the model; the reply is grounded and validated.
- **Files:** `agents/specialists/resolution.py`, `agents/prompts.py` (`RESOLUTION_SYSTEM`), `tests/agents/test_resolution.py`
- **Done when:** Actions equal `plan_actions` output; the reply passes `validate_customer_output`; grounding is measurable (F8).

**P9-7 · Escalation agent**
- **Needs:** `P9-1`
- **Build:** Escalation agent: policy rules always win; a vague model escalation is distrusted unless severity is high with enough confidence; uses `create_escalation`.
- **Files:** `agents/specialists/escalation.py`, `agents/prompts.py` (`ESCALATION_SYSTEM`), `tests/agents/test_escalation.py`
- **Done when:** Policy cases escalate to the named team; a low-confidence model escalation does not (F10).

**P9-8 · Eval case dataset**
- **Needs:** `P9-1`
- **Build:** The evaluation dataset: one case per demo ticket at least, each with a valid `expected_category`, expected escalation, and expected article.
- **Files:** `datasets/eval_cases.json`, `tests/evaluation/test_eval_cases.py`
- **Done when:** A test rejects any case whose `expected_category` is not one of the 10 categories.
- **Note:** P9-6 to P9-8 merged together on `feature/phase-9-agents-2` (PR #57). The dataset has 16 cases: the 13 demo tickets and 3 text cases.

**P9-9 · Euron LLM router**
- **Needs:** `P9-1`
- **Build:** An in-process router in `backend/app/core/llm_router.py` (no separate gateway service; ADR-0010, accepted in a limited form on the owner's decision of 2026-11-27). Three tiers: `fast` = `euri-chat-fast` (Supervisor), `smart` = `euri-chat-smart` (Resolution, Escalation), `reasoning` = `euri-reasoning` (Troubleshooting). Settings `LLM_MODEL_FAST`, `LLM_MODEL_SMART`, `LLM_MODEL_REASONING`, each falling back to `LLM_MODEL` and then to the tier default. Fallback chain `reasoning` to `smart` to `fast`; a circuit breaker per model (5 failures in 60 s open it for 60 s); the tier and usage of every call are recorded; the fake provider ignores tiers. `call_structured` gains a `tier` argument (default `smart`) and each specialist passes its own.
- **Files:** `backend/app/core/llm_router.py`, `backend/app/core/llm.py`, `backend/app/core/config.py`, `agents/specialists/` (each passes its tier), `CLAUDE.md` §10.1, `tests/unit/test_llm_router.py`, `tests/unit/test_env_settings.py`
- **Done when:** A failing tier falls back along the chain, an open breaker skips a model without calling it, and the fake provider is unchanged. Tests use monkeypatched clients and never call Euron (F14).

**P9-10 · Euron embeddings provider**
- **Needs:** `P5-2`, `P9-1`
- **Build:** `EuronEmbeddings` in `rag/embeddings.py` over the OpenAI-compatible embeddings endpoint, model `euri-embedding` by default, with batching. The vector dimension is read from the first response and checked against `EMBEDDING_DIMENSIONS`, with a clear error on a mismatch. Settings `EMBEDDING_PROVIDER=euron`, `EMBEDDING_MODEL`, `EMBEDDING_BASE_URL` (falls back to `LLM_BASE_URL`); the key falls back to `LLM_API_KEY`. `rag/` receives these as arguments and imports nothing from `app`; the selector in `backend/app/services/` builds it.
- **Files:** `rag/embeddings.py`, `backend/app/core/config.py`, `backend/app/services/vector_store_factory.py` (or the existing selector), `CLAUDE.md` §10.1, `tests/rag/test_euron_embeddings.py`, `tests/unit/test_env_settings.py`
- **Done when:** Batching, the dimension check and the key and URL fallbacks are proven against a monkeypatched client (F5, F14). Switching providers needs `POST /knowledge/reindex`.

---

## Phase 10 — Workflow graph and trace

> Depends on: Phase 9. Unblocks: Phase 11.
> Merge order: P10-1 first. P10-2, P10-3, P10-4, and P10-6 in parallel. P10-5 last (it wires the nodes). P10-7 after P10-5.

| Task | Covers | Branch | Status |
|------|--------|--------|--------|
| P10-1 · Support state and checkpointer | F11 | `feature/graph-state-checkpointer` | Completed ✅ |
| P10-2 · Supervisor graph nodes | F2, F3 | `feature/graph-nodes-supervisor` | Completed ✅ |
| P10-3 · Investigate graph nodes | F4, F5, F7 | `feature/graph-nodes-investigate` | Completed ✅ |
| P10-4 · Resolution and risk nodes | F9, F10 | `feature/graph-nodes-resolution` | Completed ✅ |
| P10-5 · Graph wiring and run API | F11 | `feature/graph-run-api` | Completed ✅ |
| P10-6 · Workflow tracer and events API | F13 | `feature/workflow-tracer-events` | Completed ✅ |
| P10-7 · Agents overview API (`GET /agents`) | F13 | `feature/api-agents` | Completed ✅ |

#### Task definitions

**P10-1 · Support state and checkpointer**
- **Needs:** `P9-1`
- **Build:** `SupportState` with reducers (`errors` and `completed_nodes` append, `token_usage` sums via `merge_usage`), the `step_count` and `route_history` fields the run budgets in `CLAUDE.md` §7.2 are counted from, and the checkpointer (`InMemorySaver` for `:memory:`, `AsyncSqliteSaver` for a file).
- **Files:** `agents/state.py`, `agents/checkpointer.py`, `tests/workflow/test_state.py`, `pyproject.toml` (adds `langgraph-checkpoint-sqlite`)
- **Done when:** Reducers never overwrite; the right saver is chosen from `CHECKPOINT_DB_PATH`.

**P10-2 · Supervisor graph nodes**
- **Needs:** `P10-1`, `P9-2`
- **Build:** Graph nodes for the supervisor: `understand_ticket`, `classify_severity`, `ticket_summary`, each in the standard node shape with tracer start and finish.
- **Files:** `agents/nodes/supervisor.py`, `tests/workflow/test_nodes_supervisor.py`
- **Done when:** Each node returns a partial state dict with its id in `completed_nodes`.

**P10-3 · Investigate graph nodes**
- **Needs:** `P10-1`, `P9-3`, `P9-4`, `P9-5`
- **Build:** Graph nodes that investigate: `customer_context`, `knowledge_retrieval`, `troubleshooting`.
- **Files:** `agents/nodes/investigate.py`, `tests/workflow/test_nodes_investigate.py`
- **Done when:** Each node records its tool calls and model usage and returns a partial state dict.

**P10-4 · Resolution and risk nodes**
- **Needs:** `P10-1`, `P9-6`, `P9-7`
- **Build:** Graph nodes for the decision: `resolution_planning`, `risk_check` (`assess_risk()` returns `high` for approval-required plans, policy escalation, critical severity, injection, or failed output validation), `execute_resolution` (runs the planned actions that need no approval through `ToolRegistry.execute`), and `memory_update`.
- **Files:** `agents/nodes/decision.py`, `tests/workflow/test_risk.py`, `tests/workflow/test_execute_resolution.py`
- **Done when:** Risk is `high` in each listed case and `low` for `CD-1010`; a low-risk plan's actions run through the registry and nothing that needs approval runs.

**P10-5 · Graph wiring and run API**
- **Needs:** `P10-2`, `P10-3`, `P10-4`
- **Build:** Wire the graph and the run API: `agents/graph.py` (with `GRAPH_NODES` and `GRAPH_EDGES`), `workflow_service`, `POST /tickets/{id}/run` (202) and `GET /tickets/{id}/workflow`, both in `backend/app/api/workflow.py` rather than `tickets.py`. State is saved after every node. The approval and escalation branches are named edges to nodes that P11-1 and P11-3 add; until then a ticket that is not low risk ends the run as `failed` with an error and executes nothing.
- **Files:** `agents/graph.py`, `backend/app/services/workflow_service.py`, `backend/app/api/workflow.py`, `tests/workflow/test_graph.py`
- **Done when:** A low-risk ticket runs to END; polling `/workflow` reaches `completed`; a ticket that is not low risk executes no action; graph shape and routing are tested; the run budgets in `CLAUDE.md` §7.2 hold — a run that reaches 12 steps, a second investigation cycle, or confidence below 0.6 escalates instead of looping.

**P10-6 · Workflow tracer and events API**
- **Needs:** `P10-1`
- **Build:** `WorkflowTracer` writing `workflow_events` and never raising (`node_started`, `node_completed`, `tool_called`, `llm_called`, `approval_requested`, `approval_resolved`, `error`, `workflow_completed`) and `GET /tickets/{id}/events`.
- **Files:** `backend/app/core/observability.py`, `backend/app/api/events.py`, `tests/workflow/test_trace.py`
- **Done when:** Events include duration, tokens, and cost; a failing tracer does not fail the run; raw prompts are never stored (F13).

**P10-7 · Agents overview API (`GET /agents`)**
- **Needs:** `P10-5`
- **Build:** `GET /agents`: agent info, the graph nodes and edges, recent runs, and run statistics.
- **Files:** `backend/app/api/agents.py`, `tests/api/test_agents.py`
- **Done when:** The response matches the contract and the graph comes from `GRAPH_NODES` and `GRAPH_EDGES`.

---

## Phase 11 — Approval and escalation

> Depends on: P6-3 and Phase 10. Unblocks: the ticket action screen and `make demo`.
> Merge order: P11-1 and P11-3 in parallel. P11-2 after P11-1 and P11-3. P11-4 after P11-1 and P11-3. P11-5 last. P11-6 after P11-3.

| Task | Covers | Branch | Status |
|------|--------|--------|--------|
| P11-1 · Human approval interrupt | F9 | `feature/workflow-human-approval` | Completed ✅ |
| P11-2 · Approval decide and resume API | F9 | `feature/api-approvals-resume` | Completed ✅ |
| P11-3 · Escalation routing | F10 | `feature/workflow-escalation-routing` | Completed ✅ |
| P11-4 · Execute resolution on the shared tool path | F9 | `feature/workflow-execute-resolution` | Completed ✅ |
| P11-5 · Demo script for CD-1002 and CD-1005 | F9, F10 | `feature/demo-approval-escalation` | Completed ✅ |
| P11-6 · Escalations API (list and update) | F10 | `feature/api-escalations` | Completed ✅ |

#### Task definitions

**P11-1 · Human approval interrupt**
- **Needs:** `P10-5`, `P6-3`
- **Build:** The `human_approval` node calls `interrupt()`; the service writes `approval_requests` and sets the ticket to `waiting_on_approval`. `POST /tickets/{id}/run` returns 409 while the ticket is `waiting_on_approval`. Code before `interrupt()` is idempotent.
- **Files:** `agents/nodes/human_approval.py`, `tests/workflow/test_approval_interrupt.py`
- **Done when:** `CD-1002` pauses with a pending approval row and the ticket in `waiting_on_approval`; a second run during the pause returns 409 (F9).

**P11-2 · Approval decide and resume API**
- **Needs:** `P11-1`, `P11-3`
- **Build:** Approval API: `GET /approvals`, `GET /approvals/{id}`, `POST /approvals/{id}/approve` and `/reject`, resuming with `Command(resume=…)`.
- **Files:** `backend/app/api/approvals.py`, `backend/app/services/approval_service.py`, `tests/api/test_approvals.py`
- **Done when:** Approve resumes and finishes the run; reject routes to escalation; resuming a run that is not paused returns 409; a viewer gets 403.

**P11-3 · Escalation routing**
- **Needs:** `P10-5`
- **Build:** Escalation routing: policy cases and rejected approvals go to `escalation`, which records a named team, without an approval wait.
- **Files:** `agents/nodes/escalation.py`, `tests/workflow/test_escalation_routing.py`
- **Done when:** `CD-1005`, `CD-1006`, `CD-1009`, and `CD-1011` escalate by rule; `CD-1013` takes no export action.

**P11-4 · Execute resolution on the shared tool path**
- **Needs:** `P11-1`, `P11-3`
- **Build:** Extend `execute_resolution` (built for low-risk plans in P10-4) so that after a human approval the approved actions run through the same `ToolRegistry.execute` with `approved=True`. The automatic and approved paths stay one code path. Each action carries the idempotency key `ticket_id:tool:stable_hash(args)` and is verified by reading the record back (upstream FR-16, FR-17).
- **Files:** `agents/nodes/decision.py`, `tests/workflow/test_execute_resolution.py`
- **Done when:** The refund tool runs exactly once after approval; nothing runs unapproved; replaying the same action returns the stored result without acting again, and a resumed run does not double-execute; the stored result carries its read-back verification.

**P11-5 · Demo script for CD-1002 and CD-1005**
- **Needs:** `P11-2`, `P11-4`
- **Build:** The terminal demo: `make demo` runs `CD-1002` end to end and pauses for approval; `make demo TICKET=CD-1005` escalates.
- **Files:** `scripts/demo.py`, `Makefile`
- **Done when:** Both demos behave as stated, offline, with the fake provider.

**P11-6 · Escalations API (list and update)**
- **Needs:** `P11-3`, `P3-1`
- **Build:** Escalations API: `GET /escalations?status=` and `PATCH /escalations/{id}` (`open`, `acknowledged`, `resolved`, with a note).
- **Files:** `backend/app/api/escalations.py`, `tests/api/test_escalations.py`
- **Done when:** Responses and status changes match the contract.

---

## Phase 12 — Console shell

> Depends on: P4-1 and P3-2. Parallel with: Phases 5 through 11.
> Each P12-4 page needs its API: dashboard, audit, and settings after P4-5; tickets and customers after P4-2 and P4-3; knowledge after P5-4; agents after P10-7; escalations after P11-6. Build a page when its API lands.
> Merge order: P12-1 and P12-2 in parallel. P12-3 after both. P12-4 after P12-3.

| Task | Covers | Branch | Status |
|------|--------|--------|--------|
| P12-1 · Next.js app shell and navigation | F12 | `feature/frontend-app-shell` | Completed ✅ |
| P12-2 · Typed API client | F12 | `feature/frontend-api-client` | Completed ✅ |
| P12-3 · Login and role-aware layout | F12, N1 | `feature/frontend-auth-layout` | Completed ✅ |
| P12-4 · Read-only list pages | F12 | `feature/frontend-read-pages` | Completed ✅ |

#### Task definitions

**P12-1 · Next.js app shell and navigation**
- **Needs:** `P4-1`
- **Build:** The Next.js 15 App Router shell with TypeScript and Tailwind, the hand-written `components/ui/` kit (no UI library, no gradients), navigation declared once, and `/api/health`.
- **Files:** `frontend/app/`, `frontend/components/`, `frontend/components/layout/nav.ts`, `frontend/package.json` and its configuration files, `frontend/__tests__/` (`StatusPill`, `EmptyState`, `nav`), `.claude/hooks/pre-commit.sh` (runs the frontend lint and tests when `node_modules` exists)
- **Done when:** `npm run lint` and `npm run build` pass; the app shows the navigation.
- **Note:** the shell holds placeholder pages for eight console routes, `/login` and `/api/health`; `customers/[id]` and `tickets/[id]` arrive with P12-4 and P13-1, and `frontend/lib/` with P12-2.

**P12-2 · Typed API client**
- **Needs:** `P4-1`
- **Build:** The typed API client: bearer token in `localStorage`, a 401 redirects to `/login?reason=expired`, a `NetworkError` banner with auto-retry, types mirroring `06_API_CONTRACT.md`, and the `usePolling` hook.
- **Files:** `frontend/lib/api.ts`, `types.ts`, `hooks.ts`, `format.ts`, `cn.ts`, `frontend/__tests__/`
- **Done when:** Tests cover the 401 redirect and the retry; the service-role key appears nowhere in the frontend.

**P12-3 · Login and role-aware layout**
- **Needs:** `P12-1`, `P12-2`, `P3-2`
- **Build:** Login with the demo users and a role-aware layout: the role comes from `/auth/me`, and a viewer sees action buttons disabled (`canAct`).
- **Files:** `frontend/app/login/`, layout components
- **Done when:** Each of the three demo users can log in; viewer controls render disabled.

**P12-4 · Read-only list pages**
- **Needs:** `P12-3`, `P4-2`, `P4-3`, `P4-5`
- **Build:** Read-only pages: `/dashboard`, `/tickets`, `/customers`, `/customers/[id]`, `/knowledge`, `/escalations`, `/agents`, `/audit`, `/settings`. Build each page when its API has merged.
- **Files:** `frontend/app/(dashboard)/`
- **Done when:** Every page loads against the running backend with real data or a clear empty state.

---

## Phase 13 — Ticket workflow screen

> Depends on: Phase 11 and Phase 12. P13-3 also needs P4-4 (the reply, request-info, and escalate routes). This is the only UI phase that waits on the graph.
> Merge order: P13-1 first. P13-2 and P13-3 in parallel after it. P13-4 after both.

| Task | Covers | Branch | Status |
|------|--------|--------|--------|
| P13-1 · Ticket detail layout | F12 | `feature/frontend-ticket-layout` | Completed ✅ |
| P13-2 · Workflow steps and polling | F12, F13 | `feature/frontend-workflow-panel` | Completed ✅ |
| P13-3 · Approve, reject, reply, and escalate actions | F12, F9 | `feature/frontend-ticket-actions` | Completed ✅ |
| P13-4 · Frontend unit tests | F12 | `feature/frontend-unit-tests` | Completed ✅ |

#### Task definitions

**P13-1 · Ticket detail layout**
- **Needs:** `P12-4`, `P10-5`
- **Build:** The ticket detail layout at `/tickets/[id]`: three columns — messages and composer, customer panel, workflow panel.
- **Files:** `frontend/app/(dashboard)/tickets/[id]/page.tsx`, ticket components
- **Done when:** A ticket opens with its messages, customer context, and an empty workflow panel.

**P13-2 · Workflow steps and polling**
- **Needs:** `P13-1`, `P10-6`
- **Build:** The workflow panel: twelve steps polled every 2 s, chips, evidence, diagnosis, planned actions, and an editable reply.
- **Files:** ticket workflow components, `deriveSteps`
- **Done when:** Running a workflow shows each step finish in order until `completed`.

**P13-3 · Approve, reject, reply, and escalate actions**
- **Needs:** `P13-1`, `P11-2`, `P4-4`
- **Build:** Actions on the ticket screen: Approve and Reject (only when `approval_status` is `pending`), send reply, request info, and escalate.
- **Files:** ticket action components
- **Done when:** As the agent, `CD-1002` can be approved and replied to; as the viewer, every action stays disabled (F12).

**P13-4 · Frontend unit tests**
- **Needs:** `P13-2`, `P13-3`
- **Build:** Frontend unit tests: StatusPill, EmptyState, `WorkflowSteps.deriveSteps`, and the API helpers.
- **Files:** `frontend/__tests__/`
- **Done when:** `npm run lint`, `npm run test -- --run`, and `npm run build` all pass.

---

## Phase 14 — Evaluation and delivery

> Depends on: Phase 11 for the eval suite and the demo. Image and Terraform files do not import the graph.
> Merge order: P14-1 after Phase 11. P14-2 first, which was pulled forward (it needs only the backend and the console shell, not the graph). P14-3 and P14-4 after it, then P14-5 after P14-2 and P14-3.

| Task | Covers | Branch | Status |
|------|--------|--------|--------|
| P14-1 · Evaluation thresholds | F2, F5, F8, F10 | `feature/eval-thresholds` | Completed ✅ |
| P14-2 · Backend and frontend Dockerfiles | N8 | `feature/docker-images` | Completed ✅ |
| P14-3 · Compose stack | N8 | `feature/docker-compose` | Completed ✅ |
| P14-4 · Terraform and continuous integration (CI) scaffolds | N8 | `feature/delivery-terraform-ci` | Completed ✅ |
| P14-5 · Deployment hygiene tests | N8 | `feature/deployment-hygiene-tests` | Completed ✅ |

#### Task definitions

**P14-1 · Evaluation thresholds**
- **Needs:** `P11-5`, `P9-8`
- **Build:** The evaluation suite over `datasets/eval_cases.json` with thresholds that fail the build: classification ≥ 0.80, retrieval hit-rate@3 ≥ 0.75, escalation correctness ≥ 0.90, citation rate ≥ 0.90, grounding rate ≥ 0.90.
- **Files:** `tests/evaluation/`
- **Done when:** The suite passes offline and fails when any threshold is missed.

**P14-2 · Backend and frontend Dockerfiles**
- **Needs:** `P1-1`, `P12-1`
- **Note:** pulled forward at the owner's request (2026-11-22), ahead of the graph (P10-5): `backend/` and `frontend/` already run, so the Needs line was relaxed from `P10-5` to `P1-1` and `P12-1`. The images were written and checked statically (`tests/deployment/test_dockerfiles.py`) but NOT built when the task merged: the Docker daemon was not running. On 2026-11-27 both images were built and reported healthy inside the Compose stack (`MEMORY.md`, First Docker bring-up). The backend Dockerfile copies only the packages that exist today.
- **Build:** Dockerfiles: the backend is multi-stage `python:3.12-slim`, non-root user `app`, `HEALTHCHECK` on `/health/live`, built from the repository root; the frontend is `node:22-alpine` with `output: "standalone"`, non-root, `HEALTHCHECK` on `/api/health`.
- **Files:** `backend/Dockerfile`, `frontend/Dockerfile`, `.dockerignore`, `frontend/.dockerignore`, `tests/deployment/test_dockerfiles.py`
- **Done when:** Both images build and report healthy.

**P14-3 · Compose stack**
- **Note:** its Needs line never named the graph, and with P14-2 relaxed the chain to the graph is gone, so it ran ahead of Phase 10. Host ports are `${BACKEND_PORT:-8000}` and `${FRONTEND_PORT:-3000}`. `docker compose config -q` passes and `tests/deployment/test_compose.py` checks the file statically. The stack was NOT brought up when the task merged (the Docker daemon was not running). On 2026-11-27 it was brought up and all four services reported healthy (`MEMORY.md`, First Docker bring-up).
- **Needs:** `P14-2`
- **Build:** The Compose stack: frontend → backend → redis and qdrant, `depends_on: service_healthy`, named volumes, `restart: unless-stopped`. Postgres was added on 2026-11-27 at the owner's request (five services, the backend on Postgres and Qdrant; a sixth, `worker`, was added on 2026-12-05 after the phase, see `MEMORY.md`).
- **Files:** `docker-compose.yml`, `tests/deployment/test_compose.py`
- **Done when:** `docker compose config -q` succeeds and the stack comes up healthy.

**P14-4 · Terraform and continuous integration (CI) scaffolds**
- **Needs:** `P14-2`
- **Build:** Terraform for Amazon Web Services (AWS), Azure, and Google Cloud Platform (GCP) from shared modules (networking, container registry, secrets, compute, load balancer, monitoring, redis) with `environments/{dev,staging,prod}` var-files, the five deploy scripts (`--auto-approve` refused for staging and prod), and five GitHub workflows (`test`, `security`, `docker-build`, `terraform-validate`, `_deploy`).
- **Files:** `deployment/`, `.github/workflows/`, `Makefile`
- **Done when:** `make terraform-validate` passes locally. Nothing is applied and no workflow is claimed to have run.

**P14-5 · Deployment hygiene tests**
- **Needs:** `P14-2`, `P14-3`
- **Build:** Deployment hygiene tests: compose services, non-root Dockerfiles with `HEALTHCHECK`, no committed `.env`; and `BASE_URL=http://localhost:8000 make smoke`.
- **Files:** `tests/deployment/`, `deployment/scripts/smoke_test.sh`, `Makefile` (the `smoke` target)
- **Done when:** The tests pass and the smoke test passes against the local stack.

---

## Finished when

The whole project is finished only when all of these are true. The first three are the acceptance bar from `PLAN.md`:

- Every requirement F1–F14 and N1–N8 has at least one passing test (the **Covers** column maps each to its tasks).
- `make test` passes with no network and no API key, and the five evaluation thresholds are met.
- `make demo` pauses on `CD-1002` for approval and escalates `CD-1005` by rule; `CD-1013` exports nothing; a viewer gets 403 on run, reply, and approve.
- `docker compose config -q` and `make terraform-validate` pass locally.
- All 84 tasks are Completed ✅ and the Progress summary reads 84 of 84.
- The Honest status in `MEMORY.md` is still true: it must keep saying no cloud credentials were used, nothing was applied, and no GitHub Actions run happened, until they really have.

---

## Dependency overview

```text
P1 Runtime
  └─► P2 Data
        ├─► P3 Identity ─► P4 Support API ─► P12 Console shell ─┐
        ├─► P5 Knowledge ─────────────────────────────────────┐ │
        ├─► P6 Tools ─────────────────────────────────────────┤ │
        └─► P7 Guardrails ─► P8 Memory ───────────────────────┤ │
                              │                               │ │
                              └─► P9 Specialists ◄────────────┘ │
                                    └─► P10 Graph                │
                                          └─► P11 Approval       │
                                                └─► P13 Ticket UI ◄┘
                                                      └─► P14 Eval and delivery
```

Phases 4, 5, 6, and 7 start together once Phase 2 has merged. Phase 4 also waits for P3-1, and Phase 5 for P3-3 (and P3-1 for P5-4). Phase 12 starts when the API contract exists and does not wait for agents. Phase 13 is the join of the console shell and the approval workflow.

---

## Work added after Phase 14

Not a build phase and not counted below. On 2026-12-05 the Knowledge Hub document ingestion was added and validated locally (backend pipeline, worker job, tenant isolation, console tabs, live Docker check). Its detail is in `MEMORY.md` Honest status and `PLAN.md`.

**2026-12-08**

| Work | Status | What is verified |
|---|---|---|
| PostgreSQL and Redis only; pgvector replaces Qdrant | Completed ✅ | Ran in Docker: login, search, refund approval. Pushed |
| Documents flattened into `docs/`, Mermaid diagrams, `internal/` untracked | Completed ✅ | Document tests. Pushed; the diagrams were not previewed |
| Azure and GCP removed; AWS Terraform and scripts completed | Completed ✅ | `terraform validate` only: never planned or applied |
| Alembic migrations | Completed ✅ | Tests, and the existing local database was adopted |
| Row-level security for application sessions | Completed ✅ | Full test run and Docker check passed on 2026-12-08 |
| Email and password sign-in (the app's own, no outside service); unsafe-settings guard | Completed ✅ | Tests pass; tried on the Docker stack on 2026-12-08 |
| GitHub test and security jobs | Pending ❌ | Fixes written; not yet pushed or confirmed |
| Root documents and API contract updated | Completed ✅ | Document tests |
| Cloud database: Supabase PostgreSQL instead of RDS (Terraform, `sslmode` support, ADR 0015) | Completed ✅ | Terraform validates and tests pass; not run against a real Supabase project |
| AWS deployment: deploy workflow, domain, backups | Pending ❌ | Deferred by the owner |

## Progress summary

| Phase | Name | Tasks | Completed |
|-------|------|-------|-----------|
| 1 | Runtime skeleton | 19 | 19 |
| 2 | Persistence and demo data | 4 | 4 |
| 3 | Identity and request guards | 4 | 4 |
| 4 | Support API | 5 | 5 |
| 5 | Knowledge pipeline | 4 | 4 |
| 6 | Tools and mocks | 5 | 5 |
| 7 | Rules and guardrails | 4 | 4 |
| 8 | Memory | 3 | 3 |
| 9 | Specialist agents | 10 | 10 |
| 10 | Workflow graph and trace | 7 | 7 |
| 11 | Approval and escalation | 6 | 6 |
| 12 | Console shell | 4 | 4 |
| 13 | Ticket workflow screen | 4 | 4 |
| 14 | Evaluation and delivery | 5 | 5 |
| **Total** | | **84** | **84** |
