"""Keep Supabase's public roles away from this application's tables.

Revision ID: 0004
Revises: 0003

Supabase publishes the `public` schema through its Data API and grants the `anon` and
`authenticated` roles access to every table made there. The vector and workflow-checkpoint tables
have no row-level security policy, so with the Data API on, the public `anon` key could read them.
Revoke those grants, and the grants future tables would get by default. On a database without those
roles (local Docker, tests) this does nothing. The application never connects as these roles.
"""

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"

PUBLIC_ROLES = ("anon", "authenticated")


def upgrade() -> None:
    for role in PUBLIC_ROLES:
        op.execute(
            f"""
            DO $$ BEGIN
              IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') THEN
                REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {role};
                REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM {role};
                ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM {role};
                ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON SEQUENCES FROM {role};
              END IF;
            END $$
            """
        )


def downgrade() -> None:
    # A hardening step: the earlier grants are not restored, because nothing here needs them.
    pass
