"""The Planning page's fertilisation: every Plot's balance as recorded and with its Open
fertilisations, with what was assumed where nothing is recorded yet. The applications themselves
are Operations, read and changed through `planning/operations`."""

import uuid

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import InstrumentedAttribute, Session

from cropstar_api import planned_balance
from cropstar_api.db import Db
from cropstar_api.farms import FarmMembership
from cropstar_api.models import Farm, Field, Plot
from cropstar_api.policy import Action, Actor, decide
from cropstar_api.routes.planning import Year, is_locked
from cropstar_api.routes.reports import (
    BalanceRowOut,
    PredecessorClassOut,
    SourceOut,
    balance_row,
    balance_sources,
)

router = APIRouter(prefix="/farms/{farm_id}/harvest-years/{year}/planning", tags=["planning"])


class AverageOut(BaseModel):
    first_year: int
    last_year: int
    plots: int


class BandOut(BaseModel):
    low: float
    high: float


class AssumptionOut(BaseModel):
    """The harvest assumed for a Plot without a recorded one."""

    yield_t_per_ha: float | None
    yield_basis: planned_balance.YieldBasis | None
    moisture_percent: float
    crude_protein_percent: float
    quality_basis: planned_balance.QualityBasis
    # The Farm's recorded harvests the average comes from.
    average: AverageOut | None
    # The yields the NAPV level "mittel" spans, t/ha; its middle is assumed.
    medium_band: BandOut | None


class FertilisationRowOut(BaseModel):
    plot_id: uuid.UUID
    recorded: BalanceRowOut
    planned: BalanceRowOut
    assumption: AssumptionOut | None


class FertilisationPlanOut(BaseModel):
    harvest_year: int
    locked: bool
    # Plan applications: Admins and Workers. State Plot details: Admins.
    can_edit: bool
    can_edit_details: bool
    rows: list[FertilisationRowOut]
    predecessor_classes: list[PredecessorClassOut]
    # Reasons for a chosen yield level and sources of own caps the Farm stated before.
    yield_level_reasons: list[str]
    cap_sources: list[str]
    sources: list[SourceOut]


@router.get("/fertilisation", operation_id="getFertilisationPlan")
def read_fertilisation_plan(year: Year, membership: FarmMembership, db: Db) -> FertilisationPlanOut:
    """The Planned Balance beside the recorded one. Reports never use it."""
    result = planned_balance.load(db, membership.farm_id, year)
    rules = result.rules
    names = {
        part.fertilisation.fertiliser.id: part.fertilisation.fertiliser.name
        for row in result.planned.rows
        for part in row.applied_parts
        if part.fertilisation.fertiliser
    }
    actor = Actor(membership.user_id, membership.role)
    locked = is_locked(db, membership.farm_id, year)
    activity = db.get_one(Farm, membership.farm_id).land_use_activity
    planned = {row.plot.id: row for row in result.planned.rows}
    return FertilisationPlanOut(
        harvest_year=year,
        locked=locked,
        can_edit=bool(decide(actor, Action.EDIT_PLAN)),
        can_edit_details=not locked and bool(decide(actor, Action.EDIT_AREA_DETAILS)),
        rows=[
            FertilisationRowOut(
                plot_id=row.plot.id,
                recorded=balance_row(row, names, rules, activity),
                planned=balance_row(planned[row.plot.id], names, rules, activity),
                assumption=_assumption(result.assumptions.get(row.plot.id)),
            )
            for row in result.recorded.rows
        ],
        predecessor_classes=[
            PredecessorClassOut(key=key, label=label, credit=float(credit))
            for key, label, credit in rules.predecessor_classes()
        ],
        yield_level_reasons=_stated(db, membership.farm_id, Plot.yield_level_reason),
        cap_sources=_stated(db, membership.farm_id, Plot.cap_source),
        sources=balance_sources(rules, result.planned.rows),
    )


def _stated(
    db: Session, farm_id: uuid.UUID, column: InstrumentedAttribute[str | None]
) -> list[str]:
    """Every text the Farm has stated in this column, of any year, to choose from again."""
    query = (
        select(column)
        .join(Field, Plot.field_id == Field.id)
        .where(Field.farm_id == farm_id, column.is_not(None))
        .distinct()
        .order_by(column)
    )
    return [text for text in db.scalars(query) if text]


def _assumption(found: planned_balance.Assumption | None) -> AssumptionOut | None:
    if found is None:
        return None
    average = found.average
    band = found.medium_band
    return AssumptionOut(
        yield_t_per_ha=None if found.yield_t_per_ha is None else float(found.yield_t_per_ha),
        yield_basis=found.yield_basis,
        moisture_percent=float(found.moisture_percent),
        crude_protein_percent=float(found.crude_protein_percent),
        quality_basis=found.quality_basis,
        average=None
        if average is None
        else AverageOut(
            first_year=average.first_year, last_year=average.last_year, plots=average.plots
        ),
        medium_band=None if band is None else BandOut(low=float(band[0]), high=float(band[1])),
    )
