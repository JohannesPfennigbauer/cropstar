"""Crop Plan entries per Plot and later Harvest Year

Revision ID: 0025
Revises: 0024
Create Date: 2026-12-21
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0025"
down_revision: str | None = "0024"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "crop_plan_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("plot_id", sa.Uuid(), nullable=False),
        sa.Column("harvest_year", sa.SmallInteger(), nullable=False),
        sa.Column("land_use_code", sa.String(length=10), nullable=False),
        sa.Column("land_use_name", sa.String(length=200), nullable=False),
        sa.Column("seed_id", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_by_id", sa.Uuid(), nullable=True),
        sa.CheckConstraint(
            "harvest_year BETWEEN 1990 AND 2200",
            name=op.f("ck_crop_plan_entries_harvest_year_in_range"),
        ),
        sa.ForeignKeyConstraint(
            ["plot_id"],
            ["plots.id"],
            name=op.f("fk_crop_plan_entries_plot_id_plots"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["seed_id"],
            ["farm_inputs.id"],
            name=op.f("fk_crop_plan_entries_seed_id_farm_inputs"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_crop_plan_entries_updated_by_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_crop_plan_entries")),
        sa.UniqueConstraint(
            "plot_id", "harvest_year", name=op.f("uq_crop_plan_entries_plot_id_harvest_year")
        ),
    )
    op.create_index(
        op.f("ix_crop_plan_entries_plot_id"), "crop_plan_entries", ["plot_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_crop_plan_entries_plot_id"), table_name="crop_plan_entries")
    op.drop_table("crop_plan_entries")
