"""A Farm's Crop Values: its own values per crop and per seed, layered over the reference data.

A seed's own value wins over the crop's, the crop's over the reference. Missing stays missing:
no value is ever assumed to be 0.
"""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field, fields
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from cropstar_api.models import CropValue
from cropstar_api.rotation_knowledge import Knowledge


@dataclass(frozen=True)
class Override:
    break_years: int | None = None
    n_effect_kg_ha: Decimal | None = None
    gross_margin_eur_ha: Decimal | None = None

    def __bool__(self) -> bool:
        return any(getattr(self, f.name) is not None for f in fields(self))


def layered(*layers: Override | None) -> Override:
    """Per value, the first layer that states it."""
    result = {}
    for f in fields(Override):
        result[f.name] = next(
            (
                getattr(layer, f.name)
                for layer in layers
                if layer is not None and getattr(layer, f.name) is not None
            ),
            None,
        )
    return Override(**result)


@dataclass(frozen=True)
class FarmValues:
    # Keyed by crop value key, and by seed.
    crops: Mapping[str, Override] = field(default_factory=dict)
    seeds: Mapping[uuid.UUID, Override] = field(default_factory=dict)

    def for_code(
        self, known: Knowledge, land_use_code: str, seed_id: uuid.UUID | None = None
    ) -> Override:
        """The Farm's own values for a Land Use, with the seed's on top of the crop's."""
        key = known.value_key(land_use_code)
        return layered(
            self.seeds.get(seed_id) if seed_id else None, self.crops.get(key) if key else None
        )


def override_of(row: CropValue) -> Override:
    return Override(row.break_years, row.n_effect_kg_ha, row.gross_margin_eur_ha)


def load(db: Session, farm_id: uuid.UUID) -> FarmValues:
    crops: dict[str, Override] = {}
    seeds: dict[uuid.UUID, Override] = {}
    for row in db.scalars(select(CropValue).where(CropValue.farm_id == farm_id)):
        if row.seed_id is None:
            crops[row.crop] = override_of(row)
        else:
            seeds[row.seed_id] = override_of(row)
    return FarmValues(crops, seeds)
