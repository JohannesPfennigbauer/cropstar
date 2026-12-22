"""The Planning page's Operations: every Operation of a Harvest Year's Plots, read and planned in
batches. Thin: the rules are in the Task lifecycle and `tasks.replanning`."""

import uuid
from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from pydantic import Field as PydanticField
from sqlalchemy import select
from sqlalchemy.orm import Session

from cropstar_api import operation_suggestions as suggestions
from cropstar_api import rotation_knowledge
from cropstar_api.db import Db
from cropstar_api.farms import FarmMembership
from cropstar_api.models import (
    FarmInput,
    Field,
    Membership,
    Operation,
    Plot,
    Priority,
    Task,
    TaskStatus,
)
from cropstar_api.operation_details import OperationDetails, from_stored
from cropstar_api.policy import Action, Actor, decide
from cropstar_api.routes.note_sources import NoteSource, note_source
from cropstar_api.routes.planning import Year, is_locked
from cropstar_api.routes.tasks import Description, Title, task_errors
from cropstar_api.tasks.lifecycle import week_start
from cropstar_api.tasks.replanning import (
    OperationEdit,
    PlannedOperation,
    Replanning,
    TaskDetails,
)
from cropstar_api.tasks.repository import SqlTaskRepository

router = APIRouter(prefix="/farms/{farm_id}/harvest-years/{year}/planning", tags=["planning"])


class PlanningTaskDetails(BaseModel):
    """What the Operation's Task keeps besides its plan; restores it when an edit is undone."""

    title: Title | None = None
    description: Description | None = None
    due_date: date | None = None
    assignee_id: uuid.UUID | None = None
    stage_id: uuid.UUID | None = None
    priority: Priority = Priority.NONE


class PlannedOperationOut(BaseModel):
    operation_id: uuid.UUID
    task_id: uuid.UUID
    plot_id: uuid.UUID
    operation_type: str
    # The Monday of the planned calendar week.
    planned_week: date | None
    planned_details: OperationDetails | None
    done: bool
    performed_on: date | None
    actual_details: OperationDetails | None
    task: PlanningTaskDetails


class HistoryOrigin(BaseModel):
    """As the Farm did it the last time it grew this Land Use."""

    kind: Literal["history"] = "history"
    harvest_year: int
    # Field and Plot number, e.g. "7.2".
    plot: str


class BaseSequenceOrigin(BaseModel):
    kind: Literal["base_sequence"] = "base_sequence"
    sources: list[NoteSource]


class OperationSuggestionOut(BaseModel):
    """An Operation the Farm's habit or the Base Sequence suggests for a Plot; not stored."""

    plot_id: uuid.UUID
    operation_type: str
    planned_week: date
    planned_details: OperationDetails | None
    origin: HistoryOrigin | BaseSequenceOrigin = PydanticField(discriminator="kind")


class OperationPlanOut(BaseModel):
    harvest_year: int
    locked: bool
    can_edit: bool
    operations: list[PlannedOperationOut]
    suggestions: list[OperationSuggestionOut]


class OperationState(BaseModel):
    """How an Operation should be."""

    operation_type: str
    # Any day of the calendar week.
    planned_week: date | None = None
    planned_details: OperationDetails | None = None
    # Done with Actual Details as planned; a Done Operation set to not done is reopened.
    done: bool = False
    performed_on: date | None = None
    # Used only when the Operation is new.
    task: PlanningTaskDetails | None = None


class OperationStateEdit(BaseModel):
    """Creates or changes an Operation, or with no state, removes it. New ones bring their id."""

    operation_id: uuid.UUID
    plot_id: uuid.UUID
    state: OperationState | None


class OperationEdits(BaseModel):
    edits: list[OperationStateEdit] = PydanticField(min_length=1, max_length=5000)


@router.get("/operations", operation_id="getOperationPlan")
def read_operation_plan(year: Year, membership: FarmMembership, db: Db) -> OperationPlanOut:
    return _operation_plan(db, membership, year)


@router.post("/operations", operation_id="applyOperationEdits")
def apply_operation_edits(
    year: Year, body: OperationEdits, membership: FarmMembership, db: Db
) -> OperationPlanOut:
    """Applies a batch of Operation edits at once, or none of them. Equal plans share a Task;
    Done Operations stay as they are. Admins and Workers; not in a Locked Harvest Year."""
    # A locked year answers as for the Crop Plan, not as a role would.
    if is_locked(db, membership.farm_id, year):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="harvest_year_locked")
    with task_errors():
        Replanning(SqlTaskRepository(db)).replan(
            Actor(membership.user_id, membership.role),
            membership.farm_id,
            year,
            [_edit(edit) for edit in body.edits],
        )
    return _operation_plan(db, membership, year)


def _edit(edit: OperationStateEdit) -> OperationEdit:
    state = edit.state
    return OperationEdit(
        edit.operation_id,
        edit.plot_id,
        None
        if state is None
        else PlannedOperation(
            operation_type=state.operation_type,
            planned_week=state.planned_week,
            planned_details=state.planned_details,
            done=state.done,
            performed_on=state.performed_on,
            task=None if state.task is None else TaskDetails(**state.task.model_dump()),
        ),
    )


def _operation_plan(db: Session, membership: Membership, year: int) -> OperationPlanOut:
    repository = SqlTaskRepository(db)
    operations = [
        (task, operation)
        for task in repository.year_operation_tasks(membership.farm_id, year)
        for operation in task.operations
        if operation.status is not TaskStatus.DISCARDED
    ]
    return OperationPlanOut(
        suggestions=operation_suggestions(db, membership.farm_id, year, operations),
        harvest_year=year,
        locked=is_locked(db, membership.farm_id, year),
        can_edit=bool(decide(Actor(membership.user_id, membership.role), Action.EDIT_PLAN)),
        operations=[
            PlannedOperationOut(
                operation_id=operation.id,
                task_id=task.id,
                plot_id=operation.plot_id,
                operation_type=task.operation_type or "",
                planned_week=task.planned_week,
                planned_details=from_stored(operation.planned_details),
                done=operation.status is TaskStatus.DONE,
                performed_on=operation.performed_on,
                actual_details=from_stored(operation.actual_details),
                task=_task_details(task),
            )
            for task, operation in sorted(
                operations,
                key=lambda pair: (pair[0].created_at, pair[0].id, pair[1].plot_id),
            )
        ],
    )


def operation_suggestions(
    db: Session, farm_id: uuid.UUID, year: int, planned: list[tuple[Task, Operation]]
) -> list[OperationSuggestionOut]:
    """For each Plot of `year`, what its Operations do not cover yet: the season of the last
    time the Farm grew its Land Use, else the crop's Base Sequence."""
    plots = db.execute(
        select(Plot.id, Plot.land_use_code)
        .join(Field, Plot.field_id == Field.id)
        .where(Field.farm_id == farm_id, Field.harvest_year == year)
    ).all()
    past = _past_plots(db, farm_id, year, {code for _, code in plots})
    usable = {
        str(input_id)
        for input_id in db.scalars(
            select(FarmInput.id).where(
                FarmInput.farm_id == farm_id, FarmInput.archived_at.is_(None)
            )
        )
    }
    known = rotation_knowledge.knowledge()
    covered: dict[uuid.UUID, list[tuple[str, date | None]]] = {}
    for task, operation in planned:
        week = (
            week_start(operation.performed_on)
            if operation.status is TaskStatus.DONE and operation.performed_on
            else task.planned_week
        )
        covered.setdefault(operation.plot_id, []).append((task.operation_type or "", week))

    result: list[OperationSuggestionOut] = []
    for plot_id, code in plots:
        origin: HistoryOrigin | BaseSequenceOrigin
        source = suggestions.representative(past.get(code, []), year)
        if source is not None:
            season = suggestions.from_history(source, year, usable)
            origin = HistoryOrigin(
                harvest_year=source.harvest_year,
                plot=f"{source.field_number}.{source.number}",
            )
        else:
            steps = known.base_sequence(code)
            season = suggestions.from_base_sequence(steps, year)
            ids = [i for s in steps for i in (s.count_source_id, s.week_source_id)]
            origin = BaseSequenceOrigin(
                sources=[note_source(known, source_id) for source_id in dict.fromkeys(ids)]
            )
        result.extend(
            OperationSuggestionOut(
                plot_id=plot_id,
                operation_type=s.operation_type,
                planned_week=s.planned_week,
                planned_details=from_stored(s.planned_details),
                origin=origin,
            )
            for s in suggestions.uncovered(season, covered.get(plot_id, []))
        )
    return result


def _past_plots(
    db: Session, farm_id: uuid.UUID, year: int, codes: set[str]
) -> dict[str, list[suggestions.PastPlot]]:
    """Earlier years' Plots of these Land Uses with their Done Operations, by Land Use."""
    rows = db.execute(
        select(Operation, Task.operation_type, Plot, Field.number, Field.harvest_year)
        .join(Task, Operation.task_id == Task.id)
        .join(Plot, Operation.plot_id == Plot.id)
        .join(Field, Plot.field_id == Field.id)
        .where(
            Field.farm_id == farm_id,
            Field.harvest_year < year,
            Plot.land_use_code.in_(codes),
            Operation.status == TaskStatus.DONE,
            Operation.performed_on.is_not(None),
        )
        .order_by(Operation.performed_on, Operation.id)
    ).all()
    plots: dict[uuid.UUID, tuple[Plot, int, int, list[suggestions.PastOperation]]] = {}
    for operation, operation_type, plot, field_number, harvest_year in rows:
        _, _, _, operations = plots.setdefault(plot.id, (plot, field_number, harvest_year, []))
        assert operation_type is not None and operation.performed_on is not None
        operations.append(
            suggestions.PastOperation(
                operation_type,
                operation.actual_details or operation.planned_details,
                operation.performed_on,
            )
        )
    by_code: dict[str, list[suggestions.PastPlot]] = {}
    for plot, field_number, harvest_year, operations in plots.values():
        by_code.setdefault(plot.land_use_code, []).append(
            suggestions.PastPlot(
                plot.id,
                harvest_year,
                field_number,
                plot.number,
                float(plot.declared_area_ha),
                tuple(operations),
            )
        )
    return by_code


def _task_details(task: Task) -> PlanningTaskDetails:
    return PlanningTaskDetails(
        title=task.title,
        description=task.description,
        due_date=task.due_date,
        assignee_id=task.assignee_id,
        stage_id=task.stage_id,
        priority=task.priority,
    )
