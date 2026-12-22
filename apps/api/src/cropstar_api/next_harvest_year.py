"""Starting the next Harvest Year provisionally, before its eAMA export exists.

The Fields and Plots of a Harvest Year are copied into the next one with borrowed geometry.
Each new Plot takes its Land Use from its Predecessor's Crop Plan for that year, or is
"not planned yet"; the plan's later years become the new Plot's own Crop Plan, and the plan on
the old Plot stays as it was. The Area Upload of the new year later assigns these areas like
any others.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from cropstar_api import plot_lineage
from cropstar_api.land_use import UNPLANNED_CODE, UNPLANNED_NAME
from cropstar_api.models import AreaSource, CropPlanEntry, Field, Plot


class YearExists(Exception):
    """The next Harvest Year has Fields already."""


class NothingToCopy(Exception):
    """The Harvest Year has no Fields to start from."""


@dataclass(frozen=True)
class Created:
    harvest_year: int
    fields: int
    plots: int
    unplanned: int


def create_next_year(
    db: Session, farm_id: uuid.UUID, year: int, user_id: uuid.UUID, now: datetime
) -> Created:
    """Creates Harvest Year `year + 1` from `year`."""
    next_year = year + 1
    if db.scalar(select(exists().where(Field.farm_id == farm_id, Field.harvest_year == next_year))):
        raise YearExists
    fields = list(
        db.scalars(
            select(Field)
            .where(Field.farm_id == farm_id, Field.harvest_year == year)
            .order_by(Field.number)
        )
    )
    if not fields:
        raise NothingToCopy
    plans: dict[uuid.UUID, list[CropPlanEntry]] = {}
    for entry in db.scalars(
        select(CropPlanEntry)
        .join(Plot, CropPlanEntry.plot_id == Plot.id)
        .join(Field, Plot.field_id == Field.id)
        .where(Field.farm_id == farm_id, Field.harvest_year == year)
    ):
        plans.setdefault(entry.plot_id, []).append(entry)

    plot_count = unplanned = 0
    for field in fields:
        copy = Field(
            farm_id=farm_id,
            harvest_year=next_year,
            number=field.number,
            name=field.name,
            land_use_code=field.land_use_code,
            land_use_name=field.land_use_name,
            declared_area_ha=field.declared_area_ha,
            imported_at=now,
            kg_number=field.kg_number,
            ackerzahl=field.ackerzahl,
            **_borrowed(field.geometry, year),
        )
        db.add(copy)
        db.flush()
        for plot in sorted(field.plots, key=lambda p: p.number):
            plan = {entry.harvest_year: entry for entry in plans.get(plot.id, [])}
            planned = plan.get(next_year)
            new_plot = Plot(
                field_id=copy.id,
                number=plot.number,
                name=plot.name,
                land_use_code=planned.land_use_code if planned else UNPLANNED_CODE,
                land_use_name=planned.land_use_name if planned else UNPLANNED_NAME,
                declared_area_ha=plot.declared_area_ha,
                imported_at=now,
                standard_rotation_id=plot.standard_rotation_id,
                **_borrowed(plot.geometry, year),
            )
            db.add(new_plot)
            db.flush()
            plot_count += 1
            unplanned += planned is None
            for later in sorted(y for y in plan if y > next_year):
                entry = plan[later]
                db.add(
                    CropPlanEntry(
                        plot_id=new_plot.id,
                        harvest_year=later,
                        land_use_code=entry.land_use_code,
                        land_use_name=entry.land_use_name,
                        seed_id=entry.seed_id,
                        updated_at=now,
                        updated_by_id=user_id,
                    )
                )
    plot_lineage.relink(db, farm_id, next_year)
    return Created(next_year, len(fields), plot_count, unplanned)


def _borrowed(geometry: object, year: int) -> dict[str, object]:
    if geometry is None:
        return {"geometry": None, "geometry_source": AreaSource.NONE, "borrowed_from_year": None}
    return {
        "geometry": geometry,
        "geometry_source": AreaSource.BORROWED,
        "borrowed_from_year": year,
    }
