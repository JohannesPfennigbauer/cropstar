"""The Planned Balance: the field balance as recorded and as it would read if a Plot's Open
fertilisations were done as planned (see CONTEXT.md). Reports never use it.

Both balances assume the same harvest where none is recorded yet, so they differ exactly by the
planned applications: the Plot's expected yield, else the Farm's average of the Land Use over
the last three Harvest Years, else the middle of the NAPV yield level "mittel". Crude protein
and moisture, which the NAPV wheat and malting barley tables need, come from the same average,
else standard values.
"""

import enum
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, replace
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from cropstar_api import fertiliser_report, field_balance
from cropstar_api.fertilisation_rules import CropKind, RuleSet, Value
from cropstar_api.field_balance import FieldBalance, Harvest, PlotIn
from cropstar_api.models import Field, Operation, Plot, Task, TaskStatus
from cropstar_api.operation_details import FertilisationDetails, from_stored

# Assumed where the Farm has no harvest analyses of the Land Use.
STANDARD_MOISTURE_PERCENT = Decimal(14)
STANDARD_CRUDE_PROTEIN_PERCENT = Decimal(12)
AVERAGE_YEARS = 3


class YieldBasis(enum.StrEnum):
    PLOT = "plot"
    FARM_AVERAGE = "farm_average"
    MEDIUM_LEVEL = "medium_level"


class QualityBasis(enum.StrEnum):
    FARM_AVERAGE = "farm_average"
    STANDARD = "standard"


@dataclass(frozen=True)
class Average:
    """A Land Use's recorded harvests on this Farm, per hectare, weighted by area."""

    yield_t_per_ha: Decimal
    moisture_percent: Decimal | None
    crude_protein_percent: Decimal | None
    first_year: int
    last_year: int
    plots: int


@dataclass(frozen=True)
class Assumption:
    """The harvest assumed for a Plot without a recorded one."""

    yield_t_per_ha: Decimal | None
    yield_basis: YieldBasis | None
    moisture_percent: Decimal
    crude_protein_percent: Decimal
    quality_basis: QualityBasis
    average: Average | None = None
    medium_band: tuple[Decimal, Decimal] | None = None


@dataclass(frozen=True)
class PlannedBalance:
    rules: RuleSet
    recorded: FieldBalance
    planned: FieldBalance
    assumptions: dict[uuid.UUID, Assumption]


def load(db: Session, farm_id: uuid.UUID, harvest_year: int) -> PlannedBalance:
    rules, settings, previous = fertiliser_report.year_inputs(db, farm_id, harvest_year)
    plots = fertiliser_report.load_plots(db, farm_id, harvest_year)
    averages = _averages(db, farm_id, harvest_year, {p.land_use_code for p in plots})
    planned_fertilisations = _open_fertilisations(db, farm_id, [p.id for p in plots])

    assumptions: dict[uuid.UUID, Assumption] = {}
    assumed: list[PlotIn] = []
    for plot in plots:
        if any(h.yield_t_per_ha is not None for h in plot.harvests):
            assumed.append(plot)
            continue
        assumption = _assume(plot, averages.get(plot.land_use_code))
        assumptions[plot.id] = assumption
        assumed.append(_with_harvest(plot, assumption))

    # "Mittel" needs the crop, which the assumed crude protein may only now decide.
    first = field_balance.build(rules, assumed, settings, previous)
    crops = {row.plot.id: row.crop for row in first.rows}
    for index, plot in enumerate(assumed):
        found = assumptions.get(plot.id)
        crop = crops.get(plot.id)
        if found is None or found.yield_t_per_ha is not None or crop is None:
            continue
        band = rules.medium_band(crop)
        if crop.kind is CropKind.FORAGE or not isinstance(band, Value):
            continue
        low, high = band.value
        found = replace(
            found,
            yield_t_per_ha=(low + high) / 2,
            yield_basis=YieldBasis.MEDIUM_LEVEL,
            medium_band=(low, high),
        )
        assumptions[plot.id] = found
        # A yield in the middle of the "mittel" band gives that level by itself.
        assumed[index] = _with_harvest(plot, found)

    recorded = field_balance.build(rules, assumed, settings, previous)
    planned = field_balance.build(
        rules,
        [
            replace(
                p, fertilisations=p.fertilisations + tuple(planned_fertilisations.get(p.id, ()))
            )
            for p in assumed
        ],
        settings,
        previous,
    )
    return PlannedBalance(rules, recorded, planned, assumptions)


def _assume(plot: PlotIn, average: Average | None) -> Assumption:
    moisture = average.moisture_percent if average else None
    protein = average.crude_protein_percent if average else None
    basis = (
        QualityBasis.FARM_AVERAGE
        if moisture is not None and protein is not None
        else QualityBasis.STANDARD
    )
    found = Assumption(
        yield_t_per_ha=plot.expected_yield,
        yield_basis=YieldBasis.PLOT if plot.expected_yield is not None else None,
        moisture_percent=moisture if moisture is not None else STANDARD_MOISTURE_PERCENT,
        crude_protein_percent=protein if protein is not None else STANDARD_CRUDE_PROTEIN_PERCENT,
        quality_basis=basis,
    )
    if found.yield_t_per_ha is None and average is not None:
        found = replace(
            found,
            yield_t_per_ha=average.yield_t_per_ha,
            yield_basis=YieldBasis.FARM_AVERAGE,
            average=average,
        )
    return found


def _with_harvest(plot: PlotIn, assumption: Assumption) -> PlotIn:
    """The assumed harvest stands for the main product; it is no Operation."""
    harvest = Harvest(
        operation_id=plot.id,
        task_id=plot.id,
        performed_on=None,
        product=None,
        yield_t_per_ha=assumption.yield_t_per_ha,
        moisture_percent=assumption.moisture_percent,
        crude_protein_percent=assumption.crude_protein_percent,
    )
    # A recorded harvest without yield says nothing about removal; the assumption replaces it.
    return replace(plot, harvests=(harvest,))


def _averages(
    db: Session, farm_id: uuid.UUID, harvest_year: int, codes: set[str]
) -> dict[str, Average]:
    """Recorded harvests of these Land Uses in the three Harvest Years before."""
    plots = db.execute(
        select(Plot.id, Plot.land_use_code, Plot.declared_area_ha, Field.harvest_year)
        .join(Field, Plot.field_id == Field.id)
        .where(
            Field.farm_id == farm_id,
            Field.harvest_year.between(harvest_year - AVERAGE_YEARS, harvest_year - 1),
            Plot.land_use_code.in_(codes),
        )
    ).all()
    harvests = fertiliser_report.recorded_harvests(db, farm_id, [p.id for p in plots])

    found: dict[str, Average] = {}
    for code in codes:
        rows = [
            (area, year, harvests[plot_id])
            for plot_id, plot_code, area, year in plots
            if plot_code == code
            and any(h.yield_t_per_ha is not None for h in harvests.get(plot_id, ()))
        ]
        if not rows:
            continue
        area = sum((a for a, _, _ in rows), Decimal(0))
        yields = [
            (a, sum((h.yield_t_per_ha or Decimal(0) for h in done), Decimal(0)))
            for a, _, done in rows
        ]
        found[code] = Average(
            yield_t_per_ha=(sum((a * y for a, y in yields), Decimal(0)) / area).quantize(
                Decimal("0.01")
            ),
            moisture_percent=_mean([(a, h.moisture_percent) for a, _, done in rows for h in done]),
            crude_protein_percent=_mean(
                [(a, h.crude_protein_percent) for a, _, done in rows for h in done]
            ),
            first_year=min(year for _, year, _ in rows),
            last_year=max(year for _, year, _ in rows),
            plots=len(rows),
        )
    return found


def _mean(pairs: Sequence[tuple[Decimal, Decimal | None]]) -> Decimal | None:
    known = [(area, value) for area, value in pairs if value is not None]
    total = sum((area for area, _ in known), Decimal(0))
    if not known or total == 0:
        return None
    return (sum((a * v for a, v in known), Decimal(0)) / total).quantize(Decimal("0.1"))


def _open_fertilisations(
    db: Session, farm_id: uuid.UUID, plot_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[field_balance.Fertilisation]]:
    rows = db.execute(
        select(Operation, Task)
        .join(Task, Operation.task_id == Task.id)
        .where(
            Task.farm_id == farm_id,
            Operation.plot_id.in_(plot_ids),
            Operation.status == TaskStatus.OPEN,
            Task.status != TaskStatus.DISCARDED,
            Task.operation_type == "fertilisation",
        )
        .order_by(Task.planned_week, Operation.id)
    ).all()
    details = [(op, task, from_stored(op.planned_details)) for op, task in rows]
    inputs = fertiliser_report.fertilisers(
        db, farm_id, [d for _, _, d in details if isinstance(d, FertilisationDetails)]
    )
    found: dict[uuid.UUID, list[field_balance.Fertilisation]] = {}
    for operation, task, planned in details:
        # A fertilisation planned without details yet adds nothing.
        if not isinstance(planned, FertilisationDetails):
            continue
        found.setdefault(operation.plot_id, []).append(
            fertiliser_report.fertilisation(
                operation, task, planned, inputs, task.due_date or task.planned_week
            )
        )
    return found
