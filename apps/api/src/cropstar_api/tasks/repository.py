import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from cropstar_api import task_stages
from cropstar_api.models import (
    FarmInput,
    Field,
    HarvestYearLock,
    Membership,
    Operation,
    OperationType,
    Plot,
    Role,
    Task,
)


class SqlTaskRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get(self, farm_id: uuid.UUID, task_id: uuid.UUID) -> Task | None:
        return self._db.scalar(select(Task).where(Task.farm_id == farm_id, Task.id == task_id))

    def add(self, task: Task) -> None:
        self._db.add(task)
        self._db.flush()

    def delete(self, task: Task) -> None:
        self._db.delete(task)
        self._db.flush()

    def role_of(self, farm_id: uuid.UUID, user_id: uuid.UUID) -> Role | None:
        return self._db.scalar(
            select(Membership.role).where(
                Membership.farm_id == farm_id, Membership.user_id == user_id
            )
        )

    def fields(self, farm_id: uuid.UUID, ids: frozenset[uuid.UUID]) -> list[Field]:
        return list(
            self._db.scalars(select(Field).where(Field.farm_id == farm_id, Field.id.in_(ids)))
        )

    def plots(self, farm_id: uuid.UUID, ids: frozenset[uuid.UUID]) -> list[Plot]:
        return list(
            self._db.scalars(
                select(Plot)
                .join(Field, Plot.field_id == Field.id)
                .options(joinedload(Plot.field))
                .where(Field.farm_id == farm_id, Plot.id.in_(ids))
            )
        )

    def operation_type_exists(self, code: str) -> bool:
        return self._db.get(OperationType, code) is not None

    def locked_years(self, farm_id: uuid.UUID) -> frozenset[int]:
        return frozenset(
            self._db.scalars(
                select(HarvestYearLock.harvest_year).where(HarvestYearLock.farm_id == farm_id)
            )
        )

    def stage_ids(self, farm_id: uuid.UUID) -> list[uuid.UUID]:
        return [stage.id for stage in task_stages.stages(self._db, farm_id)]

    def year_operation_tasks(self, farm_id: uuid.UUID, harvest_year: int) -> list[Task]:
        return list(
            self._db.scalars(
                select(Task)
                .where(
                    Task.farm_id == farm_id,
                    Task.harvest_year == harvest_year,
                    Task.operation_type.is_not(None),
                )
                .options(
                    selectinload(Task.plots).joinedload(Plot.field),
                    selectinload(Task.operations).joinedload(Operation.plot).joinedload(Plot.field),
                )
            )
        )

    def operation_ids_taken(self, ids: set[uuid.UUID]) -> bool:
        return (
            self._db.scalar(select(Operation.id).where(Operation.id.in_(ids)).limit(1)) is not None
        )

    def flush(self) -> None:
        self._db.flush()

    def farm_input(self, farm_id: uuid.UUID, input_id: uuid.UUID) -> FarmInput | None:
        found = self._db.get(FarmInput, input_id)
        return found if found is not None and found.farm_id == farm_id else None
