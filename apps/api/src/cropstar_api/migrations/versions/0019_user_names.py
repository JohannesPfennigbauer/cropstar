"""User names, shown instead of e-mail addresses

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0019"
down_revision: str | None = "0018"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("name", sa.String(length=100), nullable=True))
    # Until people set their own: the part of the address before the @.
    op.execute("UPDATE users SET name = left(split_part(email, '@', 1), 100)")
    op.alter_column("users", "name", existing_type=sa.String(length=100), nullable=False)


def downgrade() -> None:
    op.drop_column("users", "name")
