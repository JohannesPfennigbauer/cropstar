"""Fertiliser category on Farm Inputs and the cadastral municipality of Fields, for the
fertiliser report

Revision ID: 0020
Revises: 0019
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0020"
down_revision: str | None = "0019"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_CATEGORIES = (
    "cattle_slurry",
    "pig_slurry",
    "poultry_slurry",
    "liquid_manure",
    "solid_manure",
    "rotted_manure",
    "compost",
    "mineral",
    "other_organic",
)

# Inputs started from the RSD catalogue get its category; all others stay empty until an
# Admin sets one, and the report lists them as incomplete until then.
_CATALOGUE = {
    "rindergulle_milchkuh_6000": "cattle_slurry",
    "rindergulle_milchkuh_8000": "cattle_slurry",
    "rinderstallmist_milchkuh_6000": "solid_manure",
    "rinderjauche_milchkuh_6000": "liquid_manure",
    "rindertiefstallmist_milchkuh_6000": "solid_manure",
    "rindertiefstallmist_jungvieh": "solid_manure",
    "schweinegulle_mast": "pig_slurry",
    "legehennengulle": "poultry_slurry",
    "pferdemist": "solid_manure",
    "schafmist": "solid_manure",
}


def upgrade() -> None:
    postgresql.ENUM(*_CATEGORIES, name="fertiliser_category").create(op.get_bind())
    op.add_column(
        "farm_inputs",
        sa.Column(
            "category",
            postgresql.ENUM(name="fertiliser_category", create_type=False),
            nullable=True,
        ),
    )
    for code, category in _CATALOGUE.items():
        op.execute(
            sa.text(
                "UPDATE farm_inputs SET category = CAST(:category AS fertiliser_category) "
                "WHERE kind = 'fertiliser' AND catalogue_entry = :code"
            ).bindparams(category=category, code=code)
        )
    op.add_column("fields", sa.Column("kg_number", sa.Integer(), nullable=True))
    op.create_check_constraint(
        op.f("ck_fields_kg_number_range"), "fields", "kg_number BETWEEN 1 AND 99999"
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_fields_kg_number_range"), "fields", type_="check")
    op.drop_column("fields", "kg_number")
    op.drop_column("farm_inputs", "category")
    postgresql.ENUM(name="fertiliser_category").drop(op.get_bind())
