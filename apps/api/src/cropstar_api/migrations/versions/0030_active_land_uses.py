"""Which Land Uses a Farm counts as active: what differs from the default, per AMA code.

Revision ID: 0030
Revises: 0029
Create Date: 2026-12-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0030"
down_revision: str | None = "0029"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "farms",
        sa.Column("land_use_activity", postgresql.JSONB, server_default="{}", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("farms", "land_use_activity")
