"""Farm Year Settings: what decides which fertilisation rules apply to a Farm in a Harvest Year.

A Harvest Year without settings gets an independent copy of the latest earlier year's the
first time they are read (or empty ones when there is none); changing one year never changes
another.
"""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from cropstar_api.models import FarmYearSettings

# ÖPUL 2023 measures a Farm may state; the numbers of the Sonderrichtlinie.
OEPUL_MEASURES = ("1A", "1B", "1C", "2", "6", "7", "8", "9", "16", "18", "19", "24")
# ÖPUL 16: share of the N balance carried forward (SRL 2.16): dry areas 80 %, others 60 %.
OEPUL16_FACTORS = (Decimal("0.80"), Decimal("0.60"))

_COPIED = (
    "organic",
    "oepul_measures",
    "oepul16_factor",
    "keeps_animals",
    "irrigates",
    "n_consuming_rotation",
    "seat_kg_number",
)


def settings_for(db: Session, farm_id: uuid.UUID, harvest_year: int) -> FarmYearSettings:
    """The year's settings, created as a copy of the latest earlier year's if there are none."""
    found = db.get(FarmYearSettings, (farm_id, harvest_year))
    if found is not None:
        return found
    earlier = db.scalars(
        select(FarmYearSettings)
        .where(FarmYearSettings.farm_id == farm_id, FarmYearSettings.harvest_year < harvest_year)
        .order_by(FarmYearSettings.harvest_year.desc())
        .limit(1)
    ).first()
    created = FarmYearSettings(
        farm_id=farm_id,
        harvest_year=harvest_year,
        oepul_measures=[],
        updated_at=datetime.now(UTC),
    )
    if earlier is not None:
        for name in _COPIED:
            value = getattr(earlier, name)
            setattr(created, name, list(value) if isinstance(value, list) else value)
        created.copied_from_year = earlier.harvest_year
    db.add(created)
    db.flush()
    return created


def settings_as_of(db: Session, farm_id: uuid.UUID, harvest_year: int) -> FarmYearSettings | None:
    """The settings that apply to a year without creating any: its own, else the latest earlier
    year's (what a first read would copy), else None."""
    return db.scalars(
        select(FarmYearSettings)
        .where(FarmYearSettings.farm_id == farm_id, FarmYearSettings.harvest_year <= harvest_year)
        .order_by(FarmYearSettings.harvest_year.desc())
        .limit(1)
    ).first()
