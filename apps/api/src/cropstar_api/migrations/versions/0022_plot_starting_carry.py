"""Starting ÖPUL 16 carry-over per Plot

Revision ID: 0022
Revises: 0021
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0022"
down_revision: str | None = "0021"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("plots", sa.Column("starting_carry", sa.Numeric(6, 1), nullable=True))


def downgrade() -> None:
    op.drop_column("plots", "starting_carry")
