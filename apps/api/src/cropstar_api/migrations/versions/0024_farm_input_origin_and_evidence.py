"""Origin and organic evidence of Farm Inputs

Revision ID: 0024
Revises: 0023
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0024"
down_revision: str | None = "0023"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_COLUMNS = (
    ("origin", sa.String(length=20)),
    ("origin_partner", sa.String(length=200)),
    ("origin_contract", sa.String(length=200)),
    ("organic_status", sa.String(length=20)),
    ("from_industrial_livestock", sa.Boolean()),
    ("annex_ii_entry", sa.String(length=500)),
    ("annex_ii_condition", sa.Text()),
    ("evidence_reference", sa.String(length=500)),
)


def upgrade() -> None:
    for name, type_ in _COLUMNS:
        op.add_column("farm_inputs", sa.Column(name, type_, nullable=True))


def downgrade() -> None:
    for name, _ in reversed(_COLUMNS):
        op.drop_column("farm_inputs", name)
