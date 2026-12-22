"""A Plot's expected yield (t/ha), assumed by the Planned Balance while no harvest is recorded.

Revision ID: 0029
Revises: 0028
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0029"
down_revision: str | None = "0028"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("plots", sa.Column("expected_yield_t_per_ha", sa.Numeric(6, 2), nullable=True))


def downgrade() -> None:
    op.drop_column("plots", "expected_yield_t_per_ha")
