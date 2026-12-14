"""Reports of a Farm: what an inspection or a support programme asks for."""

import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from cropstar_api import crop_production_log
from cropstar_api.crop_production_log import LogUnit, Missing
from cropstar_api.db import Db
from cropstar_api.farms import FarmMembership
from cropstar_api.models import (
    Farm,
    FarmInput,
    Field,
    HarvestYearLock,
    ImportBatch,
    ImportKind,
    Operation,
    Plot,
    Task,
    TaskStatus,
)
from cropstar_api.operation_details import from_stored
from cropstar_api.policy import Action, Actor, decide
from cropstar_api.routes.harvest_years import LockOut, Year, lock_out, require_year
from cropstar_api.routes.tasks import ImportedFrom

router = APIRouter(prefix="/farms/{farm_id}", tags=["reports"])


class ReportHeader(BaseModel):
    farm_name: str
    # The farm identity: only for those allowed to see it, else null.
    ama_farm_number: str | None
    holder_name: str | None
    street: str | None
    postcode: str | None
    town: str | None
    identity_visible: bool


class LogPlot(BaseModel):
    id: uuid.UUID
    field_number: int
    number: int


class LogTask(BaseModel):
    id: uuid.UUID
    # Set when an import created the Task; otherwise it was recorded in Cropstar.
    imported: ImportedFrom | None


class LogFarmInput(BaseModel):
    id: uuid.UUID
    name: str


class CropLogLine(BaseModel):
    performed_on: date | None
    plots: list[LogPlot]
    land_use_code: str
    land_use_name: str
    operation_type: str
    # Implement, mulched material, sowing purpose or harvested product, by Operation Type.
    detail: str | None
    farm_input: LogFarmInput | None
    amount: float | None
    unit: LogUnit | None
    tasks: list[LogTask]


class IncompleteOperationOut(BaseModel):
    operation_id: uuid.UUID
    task_id: uuid.UUID
    performed_on: date | None
    plot: LogPlot
    operation_type: str
    missing: list[Missing]


class CropLogOut(BaseModel):
    harvest_year: int
    header: ReportHeader
    # A Locked Harvest Year's log is final; an open one may still change.
    lock: LockOut | None
    lines: list[CropLogLine]
    incomplete: list[IncompleteOperationOut]


@router.get("/harvest-years/{year}/crop-log", operation_id="getCropLog")
def read_crop_log(year: Year, membership: FarmMembership, db: Db) -> CropLogOut:
    """The crop production log (_Pflanzenbaujournal_): every Done Operation on the Harvest
    Year's Plots, from Actual Details, with equal work on one day on one line."""
    actor = Actor(membership.user_id, membership.role)
    decision = decide(actor, Action.READ_REPORTS)
    if not decision:
        assert decision.denial is not None
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=decision.denial.value)
    require_year(db, membership, year)
    rows = db.execute(
        select(Operation, Task, Plot, Field)
        .join(Task, Operation.task_id == Task.id)
        .join(Plot, Operation.plot_id == Plot.id)
        .join(Field, Plot.field_id == Field.id)
        .where(
            Task.farm_id == membership.farm_id,
            Field.harvest_year == year,
            Operation.status == TaskStatus.DONE,
            Task.status != TaskStatus.DISCARDED,
        )
    ).all()
    inputs = _farm_inputs(db, membership.farm_id, [o.actual_details for o, *_ in rows])
    batches = _batches(db, {t.import_batch_id for _, t, *_ in rows if t.import_batch_id})

    def task_ref(task: Task) -> crop_production_log.TaskRef:
        batch = batches.get(task.import_batch_id) if task.import_batch_id else None
        if batch is None:
            return crop_production_log.TaskRef(task.id)
        return crop_production_log.TaskRef(task.id, batch.kind.value, batch.created_at)

    log = crop_production_log.build(
        crop_production_log.DoneOperation(
            id=operation.id,
            task=task_ref(task),
            plot=crop_production_log.PlotRef(plot.id, field.number, plot.number),
            land_use_code=plot.land_use_code,
            land_use_name=plot.land_use_name,
            operation_type=task.operation_type or "",
            performed_on=operation.performed_on,
            actual_details=from_stored(operation.actual_details),
            farm_input=inputs.get(_input_id(operation.actual_details) or uuid.UUID(int=0)),
        )
        for operation, task, plot, field in rows
    )
    farm = db.get_one(Farm, membership.farm_id)
    identity = bool(decide(actor, Action.READ_FARM_IDENTITY))
    lock = db.get(HarvestYearLock, (membership.farm_id, year))
    return CropLogOut(
        harvest_year=year,
        header=ReportHeader(
            farm_name=farm.name,
            ama_farm_number=farm.ama_farm_number if identity else None,
            holder_name=farm.holder_name if identity else None,
            street=farm.street if identity else None,
            postcode=farm.postcode if identity else None,
            town=farm.town if identity else None,
            identity_visible=identity,
        ),
        lock=lock_out(lock),
        lines=[
            CropLogLine(
                performed_on=line.performed_on,
                plots=[_plot(p) for p in line.plots],
                land_use_code=line.land_use_code,
                land_use_name=line.land_use_name,
                operation_type=line.operation_type,
                detail=line.detail,
                farm_input=LogFarmInput(id=line.farm_input.id, name=line.farm_input.name)
                if line.farm_input
                else None,
                amount=line.amount,
                unit=line.unit,
                tasks=[_task(t) for t in line.tasks],
            )
            for line in log.lines
        ],
        incomplete=[
            IncompleteOperationOut(
                operation_id=i.operation.id,
                task_id=i.operation.task.id,
                performed_on=i.operation.performed_on,
                plot=_plot(i.operation.plot),
                operation_type=i.operation.operation_type,
                missing=list(i.missing),
            )
            for i in log.incomplete
        ],
    )


def _input_id(details: dict[str, Any] | None) -> uuid.UUID | None:
    value = (details or {}).get("farm_input_id")
    return uuid.UUID(value) if isinstance(value, str) else None


def _farm_inputs(
    db: DbSession, farm_id: uuid.UUID, details: list[dict[str, Any] | None]
) -> dict[uuid.UUID, crop_production_log.FarmInputRef]:
    ids = {i for i in map(_input_id, details) if i is not None}
    if not ids:
        return {}
    query = select(FarmInput.id, FarmInput.name).where(
        FarmInput.farm_id == farm_id, FarmInput.id.in_(ids)
    )
    return {id_: crop_production_log.FarmInputRef(id_, name) for id_, name in db.execute(query)}


def _batches(db: DbSession, ids: set[uuid.UUID]) -> dict[uuid.UUID, ImportBatch]:
    if not ids:
        return {}
    return {b.id: b for b in db.scalars(select(ImportBatch).where(ImportBatch.id.in_(ids)))}


def _plot(plot: crop_production_log.PlotRef) -> LogPlot:
    return LogPlot(id=plot.id, field_number=plot.field_number, number=plot.number)


def _task(task: crop_production_log.TaskRef) -> LogTask:
    imported = (
        ImportedFrom(kind=ImportKind(task.imported_kind), imported_at=task.imported_at)
        if task.imported_kind and task.imported_at
        else None
    )
    return LogTask(id=task.id, imported=imported)
