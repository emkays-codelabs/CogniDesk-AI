"""Check that a hosted PostgreSQL (for example the Supabase session pooler) can run CogniDesk AI.

    DATABASE_URL='postgresql+asyncpg://...?sslmode=require' uv run python scripts/check_database.py

Everything runs inside one transaction that is rolled back, so the database is left unchanged. It
tries the same privileged steps the migrations and the vector store take: creating the `vector`
extension, creating the `cognidesk_rls` role, granting it to the connecting user and switching to it
with `SET LOCAL ROLE`. Exit code 0 means every check passed. It prints no password.
"""

from __future__ import annotations

import os
import sys
from urllib.parse import urlsplit

import psycopg

ROLE = "cognidesk_rls"


def libpq_url(url: str) -> str:
    return url.replace("postgresql+asyncpg://", "postgresql://", 1)


def run(url: str) -> list[tuple[str, bool, str]]:
    results: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append((name, ok, detail))

    port = urlsplit(url).port
    check(
        "uses the session pooler or a direct connection (not port 6543)",
        port != 6543,
        f"port {port}",
    )
    check(
        "TLS requested (sslmode=require or stricter)",
        "sslmode=require" in url or "sslmode=verify" in url,
    )

    with psycopg.connect(libpq_url(url), connect_timeout=15, autocommit=False) as conn:
        row = conn.execute(
            "SELECT version(), current_user, rolsuper, rolcreaterole "
            "FROM pg_roles WHERE rolname = current_user"
        ).fetchone()
        version, user, is_super, can_create_role = row
        check("connected", True, f"{version.split(',')[0]} as {user}")
        check(
            "the user may create roles", bool(is_super or can_create_role), f"superuser={is_super}"
        )

        available = conn.execute(
            "SELECT count(*) FROM pg_available_extensions WHERE name = 'vector'"
        ).fetchone()[0]
        check("the pgvector extension is available on this server", available == 1)

        try:
            conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            check("CREATE EXTENSION vector is allowed", True)
        except psycopg.Error as exc:
            conn.rollback()
            check("CREATE EXTENSION vector is allowed", False, str(exc).splitlines()[0])

        exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (ROLE,)).fetchone()
        try:
            if not exists:
                conn.execute(f"CREATE ROLE {ROLE} NOLOGIN")
            check(
                f"role {ROLE} exists or can be created",
                True,
                "exists" if exists else "created (rolled back)",
            )
            conn.execute(f"GRANT {ROLE} TO CURRENT_USER")
            check(f"GRANT {ROLE} TO CURRENT_USER works", True)
            conn.execute(f"SET LOCAL ROLE {ROLE}")
            who = conn.execute("SELECT current_user").fetchone()[0]
            check("SET LOCAL ROLE switches the session", who == ROLE, f"current_user={who}")
            conn.execute("RESET ROLE")
        except psycopg.Error as exc:
            check("role creation, grant and switch", False, str(exc).splitlines()[0])

        try:
            conn.execute("SET LOCAL app.tenant_id = '00000000-0000-0000-0000-000000000001'")
            got = conn.execute("SELECT current_setting('app.tenant_id')").fetchone()[0]
            check("SET LOCAL app.tenant_id works through the pooler", got.endswith("0001"))
        except psycopg.Error as exc:
            check("SET LOCAL app.tenant_id", False, str(exc).splitlines()[0])

        used, cap = conn.execute(
            "SELECT (SELECT count(*) FROM pg_stat_activity), "
            "current_setting('max_connections')::int"
        ).fetchone()
        check("connection headroom (informational)", cap - used >= 10, f"{used} in use of {cap}")
        conn.rollback()
    return results


def main() -> int:
    url = os.environ.get("DATABASE_URL", "")
    if not url:
        print("Set DATABASE_URL first (it is not printed).", file=sys.stderr)
        return 2
    try:
        results = run(url)
    except psycopg.Error as exc:
        print(f"FAIL  could not connect or query: {str(exc).splitlines()[0]}")
        return 1
    for name, ok, detail in results:
        print(f"{'ok  ' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))
    return 0 if all(ok for _, ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
