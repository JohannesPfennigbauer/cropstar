"""Optional Task titles: Operations are named by their type and details

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-05
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column("tasks", "title", existing_type=sa.String(200), nullable=True)


def downgrade() -> None:
    op.execute("UPDATE tasks SET title = coalesce(operation_type, 'task') WHERE title IS NULL")
    op.alter_column("tasks", "title", existing_type=sa.String(200), nullable=False)
