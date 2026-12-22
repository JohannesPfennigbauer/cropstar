"""Planning many Operations at once: the Planning page states how each touched Operation should
be, and Tasks are formed, joined and dissolved to match (see `bundling`). All or nothing.
"""

import json
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Protocol

from cropstar_api.models import Operation, Plot, Priority, Task, TaskStatus
from cropstar_api.operation_details import OperationDetails, from_stored
from cropstar_api.policy import Action, Actor, TaskFacts, decide
from cropstar_api.tasks import bundling
from cropstar_api.tasks.lifecycle import (
    AreaNotFoundError,
    ForbiddenError,
    InvalidTransitionError,
    OperationDoneError,
    TaskLifecycle,
    TaskRepository,
    UnknownOperationTypeError,
    week_start,
)


@dataclass(frozen=True)
class TaskDetails:
    """What a Task keeps besides its plan; used when an Operation needs a new Task."""

    title: str | None = None
    description: str | None = None
    due_date: date | None = None
    assignee_id: uuid.UUID | None = None
    stage_id: uuid.UUID | None = None
    priority: Priority = Priority.NONE


@dataclass(frozen=True)
class PlannedOperation:
    operation_type: str
    planned_week: date | None
    planned_details: OperationDetails | None
    done: bool = False
    performed_on: date | None = None
    task: TaskDetails | None = None


@dataclass(frozen=True)
class OperationEdit:
    """How one Operation should be; no state deletes it. New Operations bring their own id."""

    operation_id: uuid.UUID
    plot_id: uuid.UUID
    state: PlannedOperation | None


class OperationIdTakenError(AreaNotFoundError):
    """A new Operation's id belongs to another one, elsewhere."""

    code = "operation_id_taken"


class PlanningRepository(TaskRepository, Protocol):
    def year_operation_tasks(self, farm_id: uuid.UUID, harvest_year: int) -> list[Task]:
        """The Tasks with Operations of a Harvest Year, with Operations and their Plots."""
        ...

    def operation_ids_taken(self, ids: set[uuid.UUID]) -> bool: ...

    def flush(self) -> None: ...


class Replanning(TaskLifecycle):
    _repository: PlanningRepository

    def __init__(
        self, repository: PlanningRepository, clock: Callable[[], datetime] | None = None
    ) -> None:
        if clock is None:
            super().__init__(repository)
        else:
            super().__init__(repository, clock)

    def replan(
        self,
        actor: Actor,
        farm_id: uuid.UUID,
        harvest_year: int,
        edits: Sequence[OperationEdit],
    ) -> None:
        self._require_planning(actor, farm_id, harvest_year)
        plots = self._plots(farm_id, harvest_year, {edit.plot_id for edit in edits})
        tasks = self._repository.year_operation_tasks(farm_id, harvest_year)
        operations = {op.id: op for task in tasks for op in task.operations}
        new_ids = {e.operation_id for e in edits if e.operation_id not in operations}
        if self._repository.operation_ids_taken(new_ids):
            raise OperationIdTakenError("operation id in use")

        now = self._clock()
        touched: dict[uuid.UUID, Task] = {}
        moving: list[bundling.Moving] = []
        added: dict[uuid.UUID, tuple[Operation, PlannedOperation]] = {}
        completing: list[tuple[Operation, PlannedOperation]] = []
        deleted: list[Operation] = []
        for edit in edits:
            operation = operations.get(edit.operation_id)
            state = edit.state
            if operation is not None:
                if operation.plot_id != edit.plot_id:
                    raise AreaNotFoundError("the Operation is on another Plot")
                if operation.status is TaskStatus.DISCARDED:
                    raise InvalidTransitionError("a discarded Operation cannot be planned")
                touched[operation.task_id] = operation.task
            if state is None:
                if operation is not None:
                    if operation.status is TaskStatus.DONE:
                        raise OperationDoneError("reopen a Done Operation before removing it")
                    deleted.append(operation)
                continue

            if not self._repository.operation_type_exists(state.operation_type):
                raise UnknownOperationTypeError(state.operation_type)
            stored = self.stored_details(farm_id, state.operation_type, state.planned_details)
            week = None if state.planned_week is None else week_start(state.planned_week)
            key = bundling.Key(state.operation_type, week, _canonical(stored))
            if operation is None:
                operation = Operation(
                    id=edit.operation_id,
                    plot_id=edit.plot_id,
                    plot=plots[edit.plot_id],
                    status=TaskStatus.OPEN,
                    planned_details=stored,
                )
                added[operation.id] = (operation, state)
                moving.append(bundling.Moving(operation.id, operation.plot_id, key))
            else:
                was_done = operation.status is TaskStatus.DONE
                if was_done and not state.done:
                    operation.status = TaskStatus.OPEN
                    operation.completed_by_id = None
                    operation.completed_at = None
                if key != _key(operation.task, operation):
                    if was_done and state.done:
                        raise OperationDoneError("reopen a Done Operation before changing it")
                    if _canonical(operation.planned_details) != key.details:
                        # A draft from an earlier completion no longer describes the plan.
                        operation.actual_details = None
                    operation.planned_details = stored
                    moving.append(
                        bundling.Moving(operation.id, operation.plot_id, key, operation.task_id)
                    )
            if state.done:
                completing.append((operation, state))

        gone = {op.id for op in deleted}
        open_tasks = [
            bundling.OpenTask(
                id=task.id,
                key=bundling.Key(
                    task.operation_type or "",
                    task.planned_week,
                    _canonical(task.planned_details),
                ),
                plots={op.id: op.plot_id for op in task.operations if op.id not in gone},
                has_done=any(op.status is TaskStatus.DONE for op in task.operations),
                joinable=task.import_batch_id is None
                and any(
                    op.status is TaskStatus.OPEN for op in task.operations if op.id not in gone
                ),
            )
            for task in sorted(tasks, key=lambda t: (t.created_at, t.id))
        ]
        result = bundling.bundle(open_tasks, moving)

        by_id = {task.id: task for task in tasks}
        all_operations = operations | {op_id: op for op_id, (op, _) in added.items()}
        for operation in deleted:
            operation.task.operations.remove(operation)
        for task_id, key in result.rekeyed.items():
            self._rekey(by_id[task_id], key)
            touched[task_id] = by_id[task_id]
        for operation_id, task_id in result.placed.items():
            self._move(all_operations[operation_id], by_id[task_id])
            touched[task_id] = by_id[task_id]
        for group in result.new:
            members = [all_operations[op_id] for op_id in group.operation_ids]
            source = by_id.get(group.source) if group.source else None
            details = next(
                (added[op.id][1].task for op in members if op.id in added and added[op.id][1].task),
                None,
            )
            task = self._new_task(actor, farm_id, harvest_year, group.key, source, details, now)
            for operation in members:
                self._move(operation, task)
            self._repository.add(task)
            touched[task.id] = task

        for operation, state in completing:
            if operation.status is TaskStatus.DONE:
                operation.performed_on = state.performed_on or operation.performed_on
            else:
                self._complete(operation, actor, now, None, state.performed_on)

        for task in touched.values():
            if not task.operations:
                self._repository.delete(task)
                continue
            task.plots = sorted(
                (op.plot for op in task.operations), key=lambda p: (p.field.number, p.number)
            )
            self.touch(task)
        self._repository.flush()

    def _require_planning(self, actor: Actor, farm_id: uuid.UUID, harvest_year: int) -> None:
        decision = decide(actor, Action.EDIT_PLAN)
        if decision and harvest_year in self._locked_years(farm_id):
            decision = decide(
                actor, Action.EDIT_TASK, TaskFacts(created_by=None, harvest_year_locked=True)
            )
        if not decision:
            assert decision.denial is not None
            raise ForbiddenError(decision.denial)

    def _plots(
        self, farm_id: uuid.UUID, harvest_year: int, ids: set[uuid.UUID]
    ) -> dict[uuid.UUID, Plot]:
        plots = {plot.id: plot for plot in self._repository.plots(farm_id, frozenset(ids))}
        if len(plots) != len(ids) or any(
            plot.field.harvest_year != harvest_year for plot in plots.values()
        ):
            raise AreaNotFoundError("unknown Plot for this Harvest Year")
        return plots

    def _rekey(self, task: Task, key: bundling.Key) -> None:
        task.planned_week = key.planned_week
        task.planned_details = json.loads(key.details)
        if task.due_date and (
            key.planned_week is None or week_start(task.due_date) != key.planned_week
        ):
            task.due_date = None

    def _move(self, operation: Operation, task: Task) -> None:
        if operation.task is task:
            return
        if operation.task is not None:
            operation.task.operations.remove(operation)
        task.operations.append(operation)

    def _new_task(
        self,
        actor: Actor,
        farm_id: uuid.UUID,
        harvest_year: int,
        key: bundling.Key,
        source: Task | None,
        details: TaskDetails | None,
        now: datetime,
    ) -> Task:
        """A Task for the given plan, taking over assignee, stage and priority."""
        if source is not None:
            details = TaskDetails(
                due_date=source.due_date,
                assignee_id=source.assignee_id,
                stage_id=source.stage_id,
                priority=source.priority,
            )
        details = details or TaskDetails()
        due = details.due_date
        if due and (key.planned_week is None or week_start(due) != key.planned_week):
            due = None
        stages = self._repository.stage_ids(farm_id)
        assignee = details.assignee_id
        # Someone who has since left the Farm is not assigned again.
        if assignee and self._repository.role_of(farm_id, assignee) is None:
            assignee = None
        return Task(
            id=uuid.uuid4(),
            farm_id=farm_id,
            title=details.title,
            description=details.description,
            due_date=due,
            planned_week=key.planned_week,
            priority=details.priority,
            status=TaskStatus.OPEN,
            assignee_id=assignee,
            stage_id=details.stage_id if details.stage_id in stages else self._stage(farm_id, None),
            operation_type=key.operation_type,
            planned_details=json.loads(key.details),
            harvest_year=harvest_year,
            created_by_id=actor.user_id,
            created_at=now,
            updated_at=now,
        )


def _canonical(details: dict[str, Any] | None) -> str:
    """One text per plan, whatever order or empty fields it was given in."""
    model = from_stored(details)
    return json.dumps(
        None if model is None else model.model_dump(mode="json", exclude_none=True), sort_keys=True
    )


def _key(task: Task, operation: Operation) -> bundling.Key:
    return bundling.Key(
        task.operation_type or "", task.planned_week, _canonical(operation.planned_details)
    )
