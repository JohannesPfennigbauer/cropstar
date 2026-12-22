"""Harvest Years of a Farm, their locks and their Farm Year Settings."""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Self

from fastapi import APIRouter, HTTPException, Path, status
from pydantic import BaseModel, model_validator
from pydantic import Field as PydanticField
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from cropstar_api import next_harvest_year
from cropstar_api.db import Db
from cropstar_api.farm_year_settings import OEPUL16_FACTORS, OEPUL_MEASURES, settings_for
from cropstar_api.farms import FarmMembership
from cropstar_api.models import FarmYearSettings, Field, HarvestYearLock, Membership
from cropstar_api.policy import Action, Actor, decide
from cropstar_api.routes.farms import PersonOut

router = APIRouter(prefix="/farms/{farm_id}", tags=["harvest years"])

Year = Annotated[int, Path(ge=1990, le=2200)]


class LockOut(BaseModel):
    locked_by: PersonOut | None
    locked_at: datetime


class HarvestYearOut(BaseModel):
    year: int
    lock: LockOut | None


@router.get("/harvest-years", operation_id="listHarvestYears")
def list_harvest_years(membership: FarmMembership, db: Db) -> list[HarvestYearOut]:
    """Harvest Years the Farm has Fields in, most recent first, with their locks."""
    years = db.scalars(
        select(Field.harvest_year)
        .where(Field.farm_id == membership.farm_id)
        .distinct()
        .order_by(Field.harvest_year.desc())
    )
    locks = _locks(db, membership)
    return [HarvestYearOut(year=year, lock=lock_out(locks.get(year))) for year in years]


@router.put("/harvest-years/{year}/lock", operation_id="lockHarvestYear")
def lock_harvest_year(year: Year, membership: FarmMembership, db: Db) -> HarvestYearOut:
    """Freezes everything referring to the Harvest Year. Locking it again keeps the first lock."""
    _require_admin(membership)
    require_year(db, membership, year)
    lock = db.get(HarvestYearLock, (membership.farm_id, year))
    if lock is None:
        lock = HarvestYearLock(
            farm_id=membership.farm_id,
            harvest_year=year,
            locked_by_id=membership.user_id,
            locked_at=datetime.now(UTC),
        )
        db.add(lock)
        db.flush()
    return HarvestYearOut(year=year, lock=lock_out(lock))


@router.delete("/harvest-years/{year}/lock", operation_id="unlockHarvestYear")
def unlock_harvest_year(year: Year, membership: FarmMembership, db: Db) -> HarvestYearOut:
    _require_admin(membership)
    require_year(db, membership, year)
    lock = db.get(HarvestYearLock, (membership.farm_id, year))
    if lock is not None:
        db.delete(lock)
        db.flush()
    return HarvestYearOut(year=year, lock=None)


class NextHarvestYearOut(BaseModel):
    harvest_year: int
    fields: int
    plots: int
    # Plots without a Crop Plan for the new year: their Land Use is "not planned yet".
    unplanned: int


@router.post(
    "/harvest-years/{year}/next",
    status_code=status.HTTP_201_CREATED,
    operation_id="createNextHarvestYear",
)
def create_next_harvest_year(year: Year, membership: FarmMembership, db: Db) -> NextHarvestYearOut:
    """Starts Harvest Year `year + 1` provisionally from `year` and its Crop Plan; Admins
    only, and only while the next year has no Fields."""
    decision = decide(Actor(membership.user_id, membership.role), Action.UPLOAD_AREAS)
    if not decision:
        assert decision.denial is not None
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=decision.denial.value)
    try:
        created = next_harvest_year.create_next_year(
            db, membership.farm_id, year, membership.user_id, datetime.now(UTC)
        )
    except next_harvest_year.YearExists:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="harvest_year_exists") from None
    except next_harvest_year.NothingToCopy:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="harvest_year_not_found") from None
    return NextHarvestYearOut(
        harvest_year=created.harvest_year,
        fields=created.fields,
        plots=created.plots,
        unplanned=created.unplanned,
    )


def _require_admin(membership: Membership) -> None:
    decision = decide(Actor(membership.user_id, membership.role), Action.LOCK_HARVEST_YEAR)
    if not decision:
        assert decision.denial is not None
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=decision.denial.value)


def require_year(db: DbSession, membership: Membership, year: int) -> None:
    exists = db.scalar(
        select(Field.id)
        .where(Field.farm_id == membership.farm_id, Field.harvest_year == year)
        .limit(1)
    )
    if exists is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="harvest_year_not_found")


def _locks(db: DbSession, membership: Membership) -> dict[int, HarvestYearLock]:
    locks = db.scalars(select(HarvestYearLock).where(HarvestYearLock.farm_id == membership.farm_id))
    return {lock.harvest_year: lock for lock in locks}


def lock_out(lock: HarvestYearLock | None) -> LockOut | None:
    if lock is None:
        return None
    by = lock.locked_by
    return LockOut(
        locked_by=PersonOut(id=by.id, name=by.name) if by else None,
        locked_at=lock.locked_at,
    )


# ── Farm Year Settings ──────────────────────────────────────────────────────


class FarmYearSettingsIn(BaseModel):
    """The whole of a year's settings; null means "not stated"."""

    organic: bool | None = None
    # ÖPUL 2023 measure numbers, e.g. "1B", "6", "16".
    oepul_measures: list[str] = []
    # ÖPUL 16 carry-over share: 0.8 in the dry areas, 0.6 elsewhere (SRL 2.16).
    oepul16_factor: Decimal | None = None
    keeps_animals: bool | None = None
    irrigates: bool | None = None
    n_consuming_rotation: bool | None = None
    # Katastralgemeinde of the farm seat.
    seat_kg_number: int | None = PydanticField(default=None, ge=1, le=99999)

    @model_validator(mode="after")
    def _known(self) -> Self:
        unknown = set(self.oepul_measures) - set(OEPUL_MEASURES)
        if unknown:
            raise ValueError(f"unknown ÖPUL measures: {sorted(unknown)}")
        if self.oepul16_factor is not None:
            if "16" not in self.oepul_measures:
                raise ValueError("the ÖPUL 16 factor needs measure 16")
            if self.oepul16_factor not in OEPUL16_FACTORS:
                raise ValueError("the ÖPUL 16 factor is 0.8 or 0.6")
        return self


class FarmYearSettingsOut(FarmYearSettingsIn):
    harvest_year: int
    # The year these settings started as a copy of.
    copied_from_year: int | None
    updated_at: datetime


@router.get("/harvest-years/{year}/settings", operation_id="getFarmYearSettings")
def read_farm_year_settings(year: Year, membership: FarmMembership, db: Db) -> FarmYearSettingsOut:
    """The year's settings; the first read of a new year copies the latest earlier year's."""
    require_year(db, membership, year)
    return settings_out(settings_for(db, membership.farm_id, year))


@router.put("/harvest-years/{year}/settings", operation_id="updateFarmYearSettings")
def update_farm_year_settings(
    year: Year, body: FarmYearSettingsIn, membership: FarmMembership, db: Db
) -> FarmYearSettingsOut:
    """Admins state the year's settings; not in a Locked Harvest Year."""
    decision = decide(Actor(membership.user_id, membership.role), Action.MANAGE_FARM)
    if not decision:
        assert decision.denial is not None
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=decision.denial.value)
    require_year(db, membership, year)
    if db.get(HarvestYearLock, (membership.farm_id, year)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="harvest_year_locked")
    settings = settings_for(db, membership.farm_id, year)
    for name, value in body.model_dump().items():
        setattr(settings, name, value)
    settings.updated_at = datetime.now(UTC)
    return settings_out(settings)


def settings_out(settings: FarmYearSettings) -> FarmYearSettingsOut:
    return FarmYearSettingsOut(
        harvest_year=settings.harvest_year,
        organic=settings.organic,
        oepul_measures=sorted(settings.oepul_measures, key=OEPUL_MEASURES.index),
        oepul16_factor=settings.oepul16_factor,
        keeps_animals=settings.keeps_animals,
        irrigates=settings.irrigates,
        n_consuming_rotation=settings.n_consuming_rotation,
        seat_kg_number=settings.seat_kg_number,
        copied_from_year=settings.copied_from_year,
        updated_at=settings.updated_at,
    )
