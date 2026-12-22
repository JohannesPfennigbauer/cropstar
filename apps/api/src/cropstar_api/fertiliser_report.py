"""Loads what the field balance needs for one Farm and Harvest Year from the database.

The Plots of the year with their Field's cadastral municipality, their Predecessors with the
share they cover, and the Done fertilisations, harvests and cover-crop sowings of both (a
Predecessor's harvests tell its Luzerne dry matter). Operations of discarded Tasks do not
count; Done Operations of a partly done Task do.
"""

import uuid
from collections import defaultdict
from collections.abc import Iterable
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from cropstar_api import field_balance
from cropstar_api.farm_year_settings import settings_as_of, settings_for
from cropstar_api.fertilisation_rules import RuleSet, YieldLevel, rules_for
from cropstar_api.field_balance import (
    CoverCropCredit,
    Fertilisation,
    Fertiliser,
    FieldBalance,
    Harvest,
    PlotIn,
    Predecessor,
    PreviousYear,
)
from cropstar_api.models import (
    FarmInput,
    FarmYearSettings,
    Field,
    Operation,
    Plot,
    Task,
    TaskStatus,
    plot_predecessors,
)
from cropstar_api.operation_details import (
    FertilisationDetails,
    HarvestDetails,
    SowingDetails,
    SowingPurpose,
    from_stored,
)

_TYPES = ("fertilisation", "harvest", "sowing")


def balance(db: Session, farm_id: uuid.UUID, harvest_year: int) -> FieldBalance:
    """The field balance of a Harvest Year from what was recorded."""
    rules, settings, previous = year_inputs(db, farm_id, harvest_year)
    return field_balance.build(rules, load_plots(db, farm_id, harvest_year), settings, previous)


def year_inputs(
    db: Session, farm_id: uuid.UUID, harvest_year: int
) -> tuple[RuleSet, field_balance.Settings, PreviousYear | None]:
    """What a Harvest Year's balance builds on: its rules and settings, and the balances of every
    earlier year with Fields for the ÖPUL 16 carry-over. Earlier years read their settings
    without creating any; the asked year's are created as a copy if missing."""
    years = sorted(
        db.scalars(
            select(Field.harvest_year)
            .where(Field.farm_id == farm_id, Field.harvest_year < harvest_year)
            .distinct()
        )
    )
    previous: PreviousYear | None = None
    for year in years:
        settings = balance_settings(settings_as_of(db, farm_id, year))
        rules = rules_for(year)
        result = field_balance.build(rules, load_plots(db, farm_id, year), settings, previous)
        previous = PreviousYear(rules, settings, {row.plot.id: row for row in result.rows})
        # A gap of a whole year leaves nothing to carry over from.
        if year + 1 not in years and year + 1 != harvest_year:
            previous = None
    settings = balance_settings(settings_for(db, farm_id, harvest_year))
    return rules_for(harvest_year), settings, previous


def balance_settings(stored: FarmYearSettings | None) -> field_balance.Settings:
    if stored is None:
        return field_balance.Settings(irrigates=None)
    return field_balance.Settings(
        irrigates=stored.irrigates,
        oepul16="16" in stored.oepul_measures,
        oepul16_factor=stored.oepul16_factor,
    )


def load_plots(db: Session, farm_id: uuid.UUID, harvest_year: int) -> list[PlotIn]:
    rows = db.execute(
        select(Plot, Field)
        .join(Field, Plot.field_id == Field.id)
        .where(Field.farm_id == farm_id, Field.harvest_year == harvest_year)
    ).all()
    plot_ids = [plot.id for plot, _ in rows]
    links = _predecessor_links(db, plot_ids)
    earlier_ids = {pid for found in links.values() for pid, _ in found}
    earlier = _earlier_plots(db, earlier_ids)
    operations = _done_operations(db, farm_id, [*plot_ids, *earlier_ids])
    inputs = fertilisers(
        db,
        farm_id,
        [
            details
            for done in operations.values()
            for _, _, details in done
            if isinstance(details, FertilisationDetails)
        ],
    )

    def harvests(plot_id: uuid.UUID) -> tuple[Harvest, ...]:
        return tuple(
            _harvest(op, task, details)
            for op, task, details in operations[plot_id]
            if isinstance(details, HarvestDetails)
        )

    return [
        PlotIn(
            id=plot.id,
            field_id=field.id,
            field_number=field.number,
            field_name=field.name,
            number=plot.number,
            land_use_code=plot.land_use_code,
            land_use_name=plot.land_use_name,
            area_ha=plot.declared_area_ha,
            kg_number=field.kg_number,
            predecessors=tuple(
                Predecessor(
                    plot_id=pid,
                    harvest_year=earlier[pid][1].harvest_year,
                    field_number=earlier[pid][1].number,
                    plot_number=earlier[pid][0].number,
                    land_use_code=earlier[pid][0].land_use_code,
                    land_use_name=earlier[pid][0].land_use_name,
                    share=share,
                    harvests=harvests(pid),
                )
                for pid, share in links.get(plot.id, [])
                if pid in earlier
            ),
            harvests=harvests(plot.id),
            fertilisations=tuple(
                fertilisation(op, task, details, inputs, op.performed_on)
                for op, task, details in operations[plot.id]
                if isinstance(details, FertilisationDetails)
            ),
            ackerzahl=field.ackerzahl,
            chosen_level=YieldLevel(plot.yield_level) if plot.yield_level else None,
            chosen_level_reason=plot.yield_level_reason,
            crop_variant=plot.crop_variant,
            predecessor_class=plot.predecessor_class,
            legume_cap_condition=plot.legume_cap_condition,
            entered_cap=plot.cap_kg_n_per_ha,
            cap_source=plot.cap_source,
            note=plot.fertilisation_note,
            starting_carry=plot.starting_carry,
            cover_crop_credit=CoverCropCredit(plot.cover_crop_credit)
            if plot.cover_crop_credit
            else None,
            expected_yield=plot.expected_yield_t_per_ha,
            cover_crops=tuple(
                op.id
                for op, _, details in operations[plot.id]
                if isinstance(details, SowingDetails)
                and details.purpose is SowingPurpose.COVER_CROP
            ),
        )
        for plot, field in rows
    ]


_Done = tuple[Operation, Task, object]


def _predecessor_links(
    db: Session, plot_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[tuple[uuid.UUID, Decimal]]]:
    links: dict[uuid.UUID, list[tuple[uuid.UUID, Decimal]]] = defaultdict(list)
    if not plot_ids:
        return links
    query = select(
        plot_predecessors.c.plot_id, plot_predecessors.c.predecessor_id, plot_predecessors.c.overlap
    ).where(plot_predecessors.c.plot_id.in_(plot_ids))
    for plot_id, predecessor_id, overlap in db.execute(query):
        links[plot_id].append((predecessor_id, Decimal(str(overlap))))
    return links


def _earlier_plots(db: Session, ids: set[uuid.UUID]) -> dict[uuid.UUID, tuple[Plot, Field]]:
    if not ids:
        return {}
    rows = db.execute(
        select(Plot, Field).join(Field, Plot.field_id == Field.id).where(Plot.id.in_(ids))
    ).all()
    return {plot.id: (plot, field) for plot, field in rows}


def _done_operations(
    db: Session, farm_id: uuid.UUID, plot_ids: Iterable[uuid.UUID]
) -> defaultdict[uuid.UUID, list[_Done]]:
    found: defaultdict[uuid.UUID, list[_Done]] = defaultdict(list)
    ids = list(plot_ids)
    if not ids:
        return found
    rows = db.execute(
        select(Operation, Task)
        .join(Task, Operation.task_id == Task.id)
        .where(
            Task.farm_id == farm_id,
            Operation.plot_id.in_(ids),
            Operation.status == TaskStatus.DONE,
            Task.status != TaskStatus.DISCARDED,
            Task.operation_type.in_(_TYPES),
        )
        .order_by(Operation.performed_on, Operation.id)
    ).all()
    for operation, task in rows:
        found[operation.plot_id].append((operation, task, from_stored(operation.actual_details)))
    return found


def fertilisation(
    operation: Operation,
    task: Task,
    details: FertilisationDetails,
    inputs: dict[uuid.UUID, Fertiliser],
    day: date | None,
) -> Fertilisation:
    return Fertilisation(
        operation_id=operation.id,
        task_id=task.id,
        performed_on=day,
        fertiliser=inputs.get(details.farm_input_id) if details.farm_input_id else None,
        amount=_decimal(details.amount),
        unit=details.unit,
    )


def recorded_harvests(
    db: Session, farm_id: uuid.UUID, plot_ids: list[uuid.UUID]
) -> dict[uuid.UUID, tuple[Harvest, ...]]:
    """Done harvests of the Plots, without straw, which is a by-product."""
    return {
        plot_id: tuple(
            _harvest(op, task, details)
            for op, task, details in done
            if isinstance(details, HarvestDetails) and details.product != "straw"
        )
        for plot_id, done in _done_operations(db, farm_id, plot_ids).items()
    }


def fertilisers(
    db: Session, farm_id: uuid.UUID, details: list[FertilisationDetails]
) -> dict[uuid.UUID, Fertiliser]:
    """The Farm's fertilisers these details use, as the balance takes them."""
    ids = {d.farm_input_id for d in details if d.farm_input_id}
    if not ids:
        return {}
    query = select(FarmInput).where(FarmInput.farm_id == farm_id, FarmInput.id.in_(ids))
    return {
        item.id: Fertiliser(
            id=item.id,
            name=item.name,
            category=item.category,
            unit=item.unit,
            total_n=item.total_n,
            available_n=item.available_n,
            value_source=item.value_source,
            origin=item.origin,
        )
        for item in db.scalars(query)
    }


def _harvest(operation: Operation, task: Task, details: HarvestDetails) -> Harvest:
    return Harvest(
        operation_id=operation.id,
        task_id=task.id,
        performed_on=operation.performed_on,
        product=details.product.value if details.product else None,
        yield_t_per_ha=_decimal(details.yield_t_per_ha),
        moisture_percent=_decimal(details.moisture_percent),
        crude_protein_percent=_decimal(details.crude_protein_percent),
        note=details.note,
    )


def _decimal(value: float | None) -> Decimal | None:
    return None if value is None else Decimal(str(value))
