"""Standard Rotations per Farm and the one a Plot follows

Revision ID: 0026
Revises: 0025
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0026"
down_revision: str | None = "0025"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "standard_rotations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("farm_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("land_use_codes", postgresql.ARRAY(sa.String(length=10)), nullable=False),
        sa.Column("is_default", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["farm_id"],
            ["farms.id"],
            name=op.f("fk_standard_rotations_farm_id_farms"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_standard_rotations")),
        sa.UniqueConstraint("farm_id", "name", name=op.f("uq_standard_rotations_farm_id_name")),
    )
    op.create_index(
        op.f("ix_standard_rotations_farm_id"), "standard_rotations", ["farm_id"], unique=False
    )
    op.add_column("plots", sa.Column("standard_rotation_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_plots_standard_rotation_id_standard_rotations"),
        "plots",
        "standard_rotations",
        ["standard_rotation_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_plots_standard_rotation_id_standard_rotations"), "plots", type_="foreignkey"
    )
    op.drop_column("plots", "standard_rotation_id")
    op.drop_index(op.f("ix_standard_rotations_farm_id"), table_name="standard_rotations")
    op.drop_table("standard_rotations")
