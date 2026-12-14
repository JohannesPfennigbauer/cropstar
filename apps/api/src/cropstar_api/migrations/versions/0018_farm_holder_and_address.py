"""Farm holder and address, for the header of reports

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0018"
down_revision: str | None = "0017"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("farms", sa.Column("holder_name", sa.String(length=200), nullable=True))
    op.add_column("farms", sa.Column("street", sa.String(length=200), nullable=True))
    op.add_column("farms", sa.Column("postcode", sa.String(length=10), nullable=True))
    op.add_column("farms", sa.Column("town", sa.String(length=100), nullable=True))


def downgrade() -> None:
    for column in ("town", "postcode", "street", "holder_name"):
        op.drop_column("farms", column)
