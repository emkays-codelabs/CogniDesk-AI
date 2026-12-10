"""A password hash for people who sign in with email and password.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"


def _has_column() -> bool:
    columns = sa.inspect(op.get_bind()).get_columns("profiles")
    return any(c["name"] == "password_hash" for c in columns)


def upgrade() -> None:
    # A database adopted from before Alembic may already have it.
    if not _has_column():
        op.add_column("profiles", sa.Column("password_hash", sa.String(200), nullable=True))


def downgrade() -> None:
    op.drop_column("profiles", "password_hash")
