"""A Farm's own Crop Values per crop and per seed

Revision ID: 0027
Revises: 0026
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0027"
down_revision: str | None = "0026"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "crop_values",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("farm_id", sa.Uuid(), nullable=False),
        sa.Column("crop", sa.String(length=40), nullable=False),
        sa.Column("seed_id", sa.Uuid(), nullable=True),
        sa.Column("break_years", sa.SmallInteger(), nullable=True),
        sa.Column("n_effect_kg_ha", sa.Numeric(5, 1), nullable=True),
        sa.Column("gross_margin_eur_ha", sa.Numeric(8, 2), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["farm_id"],
            ["farms.id"],
            name=op.f("fk_crop_values_farm_id_farms"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["seed_id"],
            ["farm_inputs.id"],
            name=op.f("fk_crop_values_seed_id_farm_inputs"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_crop_values")),
        sa.UniqueConstraint(
            "farm_id",
            "crop",
            "seed_id",
            name=op.f("uq_crop_values_farm_id_crop_seed_id"),
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_index(op.f("ix_crop_values_farm_id"), "crop_values", ["farm_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_crop_values_farm_id"), table_name="crop_values")
    op.drop_table("crop_values")
