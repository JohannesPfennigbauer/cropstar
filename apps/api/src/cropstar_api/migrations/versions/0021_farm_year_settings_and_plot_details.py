"""Farm Year Settings, Ackerzahl on Fields and fertilisation details on Plots

Revision ID: 0021
Revises: 0020
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0021"
down_revision: str | None = "0020"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "farm_year_settings",
        sa.Column("farm_id", sa.Uuid(), nullable=False),
        sa.Column("harvest_year", sa.SmallInteger(), nullable=False),
        sa.Column("organic", sa.Boolean(), nullable=True),
        sa.Column(
            "oepul_measures",
            postgresql.ARRAY(sa.String(length=5)),
            server_default="{}",
            nullable=False,
        ),
        sa.Column("oepul16_factor", sa.Numeric(3, 2), nullable=True),
        sa.Column("keeps_animals", sa.Boolean(), nullable=True),
        sa.Column("irrigates", sa.Boolean(), nullable=True),
        sa.Column("n_consuming_rotation", sa.Boolean(), nullable=True),
        sa.Column("seat_kg_number", sa.Integer(), nullable=True),
        sa.Column("copied_from_year", sa.SmallInteger(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["farm_id"],
            ["farms.id"],
            name=op.f("fk_farm_year_settings_farm_id_farms"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("farm_id", "harvest_year", name=op.f("pk_farm_year_settings")),
    )
    op.add_column("fields", sa.Column("ackerzahl", sa.SmallInteger(), nullable=True))
    op.create_check_constraint(
        op.f("ck_fields_ackerzahl_range"), "fields", "ackerzahl BETWEEN 1 AND 100"
    )
    for column in (
        sa.Column("yield_level", sa.String(length=10), nullable=True),
        sa.Column("yield_level_reason", sa.String(length=500), nullable=True),
        sa.Column("crop_variant", sa.String(length=40), nullable=True),
        sa.Column("predecessor_class", sa.String(length=40), nullable=True),
        sa.Column("legume_cap_condition", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("cap_kg_n_per_ha", sa.Numeric(6, 1), nullable=True),
        sa.Column("cap_source", sa.String(length=500), nullable=True),
        sa.Column("fertilisation_note", sa.Text(), nullable=True),
    ):
        op.add_column("plots", column)


def downgrade() -> None:
    for name in (
        "fertilisation_note",
        "cap_source",
        "cap_kg_n_per_ha",
        "legume_cap_condition",
        "predecessor_class",
        "crop_variant",
        "yield_level_reason",
        "yield_level",
    ):
        op.drop_column("plots", name)
    op.drop_constraint(op.f("ck_fields_ackerzahl_range"), "fields", type_="check")
    op.drop_column("fields", "ackerzahl")
    op.drop_table("farm_year_settings")
