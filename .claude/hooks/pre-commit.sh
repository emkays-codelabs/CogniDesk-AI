#!/bin/sh
# PreToolUse hook on the Bash tool: before Claude runs `git commit`, run the fast checks.
#
# Exit 0 lets the command through. Exit 2 blocks it and shows stderr to Claude.
# It fails open: a missing tool never blocks a commit.
#
# Every commit runs (seconds, not minutes):
#   1. ruff check .
#   2. ruff format --check .
#   3. the project hygiene tests (HYGIENE below: environment template and secrets, documents,
#      glossary, stamping, repository rules)
#   4. any test file that is changed or staged in this commit
#   5. the frontend lint and tests, when frontend/node_modules exists
#
# The full backend suite (about five minutes) is opt-in here and mandatory elsewhere:
#   FULL_TESTS=1 git commit ...      (or set FULL_TESTS=1 in the environment)
# It always runs in `ship.sh` before a push and in CI (.github/workflows/test.yml).
#
# The payload is JSON on stdin and jq is not installed here, so the command is matched on the raw
# text. The match is anchored: `git commit` must start the command or follow `&&`, `||`, `;` or `|`.
# A message, file or search that only mentions the phrase does not trigger the checks.
#
# `python -m` avoids the uv script trampoline, which fails on some Windows paths.
payload=$(cat)

if ! printf '%s' "$payload" | grep -Eq '"command"[[:space:]]*:[[:space:]]*"([^"]*(&&|\|\||;|\|)[[:space:]]*)?([A-Za-z_]+=[^[:space:]]+[[:space:]]+)*git[[:space:]]+commit'; then
    exit 0
fi

if ! command -v uv >/dev/null 2>&1; then
    echo "pre-commit hook: uv not found, skipping lint and tests" >&2
    exit 0
fi

root="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
cd "$root" || exit 0

HYGIENE="tests/unit/test_repo_hygiene.py tests/unit/test_env_settings.py tests/unit/test_docs_folder.py
tests/unit/test_readme.py tests/unit/test_stamp_docs.py tests/unit/test_phase_docs.py
tests/unit/test_phase_doc_checks.py"

# The command may stage and commit in one go (`git add ... && git commit`), in which case nothing is
# staged yet when this hook runs. Check the whole tree: ruff is fast and the result is the same.
if ! out=$(uv run --quiet python -m ruff check . 2>&1); then
    echo "Commit blocked: ruff check failed." >&2
    echo "$out" | tail -25 >&2
    exit 2
fi

if ! out=$(uv run --quiet python -m ruff format --check . 2>&1); then
    echo "Commit blocked: ruff format --check failed (run: uv run python -m ruff format .)." >&2
    echo "$out" | tail -25 >&2
    exit 2
fi

full=0
case "$FULL_TESTS" in 1|true) full=1 ;; esac
case "$payload" in *FULL_TESTS=1*) full=1 ;; esac

if [ "$full" = 1 ]; then
    targets=""
    scope="full suite"
else
    changed=$(git diff --name-only HEAD -- 'tests/*.py' 2>/dev/null | grep -E '^tests/.*test_[^/]*\.py$')
    # shellcheck disable=SC2086
    targets=$(printf '%s\n' $HYGIENE $changed | sort -u | while read -r f; do [ -f "$f" ] && printf '%s ' "$f"; done)
    scope="hygiene and changed tests"
fi

# shellcheck disable=SC2086
if ! out=$(uv run --quiet python -m pytest -q -x $targets 2>&1); then
    echo "Commit blocked: tests failed ($scope)." >&2
    echo "$out" | tail -25 >&2
    exit 2
fi

if [ -f frontend/package.json ] && [ -d frontend/node_modules ] && command -v npm >/dev/null 2>&1; then
    if ! out=$(cd frontend && npm run --silent lint 2>&1 && npm run --silent test -- --run 2>&1); then
        echo "Commit blocked: frontend lint or tests failed." >&2
        echo "$out" | tail -25 >&2
        exit 2
    fi
fi

exit 0
