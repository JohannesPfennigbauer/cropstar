"""A Task's planned calendar week, taken from the due date of existing Tasks; one Operation
per Task and Plot checked at commit, so replanning can move Operations between Tasks.

Revision ID: 0028
Revises: 0027
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0028"
down_revision: str | None = "0027"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _plot_constraint(deferred: bool) -> None:
    op.drop_constraint("uq_operations_task_id", "operations", type_="unique")
    op.create_unique_constraint(
        "uq_operations_task_id",
        "operations",
        ["task_id", "plot_id"],
        deferrable=deferred or None,
        initially="DEFERRED" if deferred else None,
    )


def upgrade() -> None:
    op.add_column("tasks", sa.Column("planned_week", sa.Date(), nullable=True))
    op.execute("UPDATE tasks SET planned_week = date_trunc('week', due_date)::date")
    _plot_constraint(deferred=True)


def downgrade() -> None:
    _plot_constraint(deferred=False)
    op.drop_column("tasks", "planned_week")
