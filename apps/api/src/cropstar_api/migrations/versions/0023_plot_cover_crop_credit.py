"""Cover crop legume share and use per Plot

Revision ID: 0023
Revises: 0022
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0023"
down_revision: str | None = "0022"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("plots", sa.Column("cover_crop_credit", sa.String(length=20), nullable=True))


def downgrade() -> None:
    op.drop_column("plots", "cover_crop_credit")
