"""Row-level security on every tenant table, enforced for the application's sessions.

Revision ID: 0002
Revises: 0001

The application connects as the database owner, which skips these policies. Each application
session therefore switches to `cognidesk_rls` for its transaction (app/core/database.py), so a
query that forgets its tenant filter still sees only the current tenant's rows.
A later migration that adds a table must add the same policy; a test checks it.
"""

from alembic import op
from sqlalchemy import inspect

revision: str = "0002"
down_revision: str | None = "0001"

ROLE = "cognidesk_rls"
GRANTS = "SELECT, INSERT, UPDATE, DELETE"


def _tables() -> list[tuple[str, str]]:
    """(table, tenant column) for every table that belongs to a tenant."""
    inspector = inspect(op.get_bind())
    found = []
    for table in inspector.get_table_names():
        columns = {c["name"] for c in inspector.get_columns(table)}
        if table == "tenants":
            found.append((table, "id"))
        elif "tenant_id" in columns:
            found.append((table, "tenant_id"))
    return found


def upgrade() -> None:
    # Roles belong to the whole server, so another database may have created it already.
    op.execute(
        f"DO $$ BEGIN CREATE ROLE {ROLE} NOLOGIN; "
        "EXCEPTION WHEN duplicate_object OR unique_violation THEN NULL; END $$"
    )
    op.execute(f"GRANT {ROLE} TO CURRENT_USER")
    op.execute(f"GRANT USAGE ON SCHEMA public TO {ROLE}")
    op.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT {GRANTS} ON TABLES TO {ROLE}")
    for table, column in _tables():
        op.execute(f'GRANT {GRANTS} ON "{table}" TO {ROLE}')
        op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
        op.execute(f'DROP POLICY IF EXISTS tenant_isolation ON "{table}"')
        match = f"{column}::text = current_setting('app.tenant_id', true)"
        op.execute(
            f'CREATE POLICY tenant_isolation ON "{table}" FOR ALL '
            f"USING ({match}) WITH CHECK ({match})"
        )


def downgrade() -> None:
    for table, _ in _tables():
        op.execute(f'DROP POLICY IF EXISTS tenant_isolation ON "{table}"')
        op.execute(f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY')
        op.execute(f'REVOKE ALL ON "{table}" FROM {ROLE}')
