"""The Planning page: the Crop Plan of a Harvest Year's Plots with its Suggestions, read and
changed in batches."""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, status
from pydantic import BaseModel
from pydantic import Field as PydanticField
from sqlalchemy import select
from sqlalchemy.orm import Session

from cropstar_api import crop_plan_suggestions as suggestions
from cropstar_api import crop_values, rotation_knowledge
from cropstar_api.db import Db
from cropstar_api.farm_history import History
from cropstar_api.farms import FarmMembership
from cropstar_api.land_use import land_use_names
from cropstar_api.models import (
    CropPlanEntry,
    FarmInput,
    FarmInputKind,
    Field,
    HarvestYearLock,
    Membership,
    Plot,
    StandardRotation,
)
from cropstar_api.policy import Action, Actor, decide
from cropstar_api.routes.note_sources import NoteSource, note_source
from cropstar_api.routes.standard_rotations import StandardRotationOut, rotation_out

router = APIRouter(prefix="/farms/{farm_id}/harvest-years/{year}/planning", tags=["planning"])

Year = Annotated[int, Path(ge=1990, le=2200)]

# How many Harvest Years after the Plot's own a Crop Plan reaches.
PLAN_YEARS = 3


class SeedRef(BaseModel):
    id: uuid.UUID
    name: str
    variety: str | None


class SeedOption(SeedRef):
    # The Land Use the seed is for; seed without one fits any.
    land_use_code: str | None


class CropPlanEntryOut(BaseModel):
    plot_id: uuid.UUID
    harvest_year: int
    land_use_code: str
    land_use_name: str
    seed: SeedRef | None


class RotationOrigin(BaseModel):
    kind: Literal["standard_rotation"] = "standard_rotation"
    rotation_id: uuid.UUID
    rotation_name: str
    position: int


class SuccessorOrigin(BaseModel):
    kind: Literal["frequent_successor"] = "frequent_successor"
    # The Land Use it followed, and how often it did on this Farm.
    after_code: str
    after_name: str
    count: int


class SuggestionOut(BaseModel):
    """A Land Use the Farm's habit suggests for an unplanned year; not stored."""

    plot_id: uuid.UUID
    harvest_year: int
    land_use_code: str
    land_use_name: str
    origin: RotationOrigin | SuccessorOrigin = PydanticField(discriminator="kind")


class RotationAssignment(BaseModel):
    plot_id: uuid.UUID
    # Null: the Plot follows the Farm's default rotation.
    standard_rotation_id: uuid.UUID | None


class SuccessorCount(BaseModel):
    code: str
    count: int


class RotationBreakNote(BaseModel):
    """The Land Use returns within its Rotation Break on this ground."""

    kind: Literal["rotation_break"] = "rotation_break"
    plot_id: uuid.UUID
    harvest_year: int
    # The crop or family the break is for, e.g. "Erbse" or "Körnerleguminosen".
    name_de: str
    name_en: str
    # A source's span keeps both ends; equal when the source gives one number.
    min_years_between: int
    max_years_between: int
    last_year: int
    source: NoteSource


class RotationNote(BaseModel):
    """What the Land Use Category of the year before means for this one, described."""

    kind: Literal["rotation_note"] = "rotation_note"
    plot_id: uuid.UUID
    harvest_year: int
    text_de: str
    text_en: str
    source: NoteSource


class CropPlanOut(BaseModel):
    harvest_year: int
    # The Harvest Years the plan covers, after `harvest_year`.
    years: list[int]
    locked: bool
    can_edit: bool
    entries: list[CropPlanEntryOut]
    suggestions: list[SuggestionOut]
    # Rotation Breaks and Rotation Notes for planned and suggested cells.
    notes: list[Annotated[RotationBreakNote | RotationNote, PydanticField(discriminator="kind")]]
    rotations: list[StandardRotationOut]
    assignments: list[RotationAssignment]
    # What followed each Land Use on this Farm, most often first, for choosing quickly.
    successors: dict[str, list[SuccessorCount]]
    # The Farm's seed that can be chosen, archived seed excluded.
    seeds: list[SeedOption]


class CropPlanEdit(BaseModel):
    """Sets or, with no Land Use, clears one Plot's plan for one later Harvest Year."""

    kind: Literal["crop_plan"] = "crop_plan"
    plot_id: uuid.UUID
    harvest_year: int
    land_use_code: str | None
    seed_id: uuid.UUID | None = None


class RotationEdit(BaseModel):
    """Assigns a Standard Rotation to a Plot, or with none, lets it follow the default."""

    kind: Literal["rotation"] = "rotation"
    plot_id: uuid.UUID
    standard_rotation_id: uuid.UUID | None


PlanningEdit = Annotated[CropPlanEdit | RotationEdit, PydanticField(discriminator="kind")]


class PlanningEdits(BaseModel):
    edits: list[PlanningEdit] = PydanticField(min_length=1, max_length=5000)


@router.get("/crop-plan", operation_id="getCropPlan")
def read_crop_plan(year: Year, membership: FarmMembership, db: Db) -> CropPlanOut:
    """The Crop Plan made on the Plots of `year` for the next Harvest Years."""
    return _crop_plan(db, membership, year)


@router.post("/edits", operation_id="applyPlanningEdits")
def apply_planning_edits(
    year: Year, body: PlanningEdits, membership: FarmMembership, db: Db
) -> CropPlanOut:
    """Applies a batch of edits from the Planning page all at once, or none of them.
    Admins and Workers; not in a Locked Harvest Year."""
    decision = decide(Actor(membership.user_id, membership.role), Action.EDIT_PLAN)
    if not decision:
        assert decision.denial is not None
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=decision.denial.value)
    if is_locked(db, membership.farm_id, year):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="harvest_year_locked")
    _apply_crop_plan(db, membership, year, [e for e in body.edits if isinstance(e, CropPlanEdit)])
    _apply_rotations(db, membership, year, [e for e in body.edits if isinstance(e, RotationEdit)])
    db.flush()
    return _crop_plan(db, membership, year)


def _apply_crop_plan(
    db: Session, membership: Membership, year: int, edits: Sequence[CropPlanEdit]
) -> None:
    plot_ids = {edit.plot_id for edit in edits}
    plots = set(
        db.scalars(
            select(Plot.id)
            .join(Field, Plot.field_id == Field.id)
            .where(
                Plot.id.in_(plot_ids),
                Field.farm_id == membership.farm_id,
                Field.harvest_year == year,
            )
        )
    )
    seed_ids = {edit.seed_id for edit in edits if edit.seed_id is not None}
    seeds = {
        seed.id: seed
        for seed in db.scalars(
            select(FarmInput).where(
                FarmInput.id.in_(seed_ids), FarmInput.farm_id == membership.farm_id
            )
        )
    }
    existing = {
        (entry.plot_id, entry.harvest_year): entry
        for entry in db.scalars(select(CropPlanEntry).where(CropPlanEntry.plot_id.in_(plot_ids)))
    }
    names = land_use_names()
    now = datetime.now(UTC)
    for edit in edits:
        if edit.plot_id not in plots:
            _invalid("plot_not_in_harvest_year")
        if not year < edit.harvest_year <= year + PLAN_YEARS:
            _invalid("harvest_year_outside_plan")
        key = (edit.plot_id, edit.harvest_year)
        if edit.land_use_code is None:
            if edit.seed_id is not None:
                _invalid("seed_without_land_use")
            if key in existing:
                db.delete(existing.pop(key))
            continue
        if edit.land_use_code not in names:
            _invalid("unknown_land_use")
        seed = seeds.get(edit.seed_id) if edit.seed_id else None
        if edit.seed_id is not None:
            _check_seed(seed, edit, existing.get(key))
        entry = existing.get(key)
        if entry is None:
            entry = CropPlanEntry(plot_id=edit.plot_id, harvest_year=edit.harvest_year)
            db.add(entry)
            existing[key] = entry
        entry.land_use_code = edit.land_use_code
        entry.land_use_name = names[edit.land_use_code]
        entry.seed_id = edit.seed_id
        entry.updated_at = now
        entry.updated_by_id = membership.user_id


def _apply_rotations(
    db: Session, membership: Membership, year: int, edits: Sequence[RotationEdit]
) -> None:
    if not edits:
        return
    plots = {
        plot.id: plot
        for plot in db.scalars(
            select(Plot)
            .join(Field, Plot.field_id == Field.id)
            .where(
                Plot.id.in_({edit.plot_id for edit in edits}),
                Field.farm_id == membership.farm_id,
                Field.harvest_year == year,
            )
        )
    }
    rotations = set(
        db.scalars(
            select(StandardRotation.id).where(StandardRotation.farm_id == membership.farm_id)
        )
    )
    for edit in edits:
        plot = plots.get(edit.plot_id)
        if plot is None:
            _invalid("plot_not_in_harvest_year")
        if edit.standard_rotation_id is not None and edit.standard_rotation_id not in rotations:
            _invalid("standard_rotation_not_found")
        assert plot is not None
        plot.standard_rotation_id = edit.standard_rotation_id


def _check_seed(seed: FarmInput | None, edit: CropPlanEdit, entry: CropPlanEntry | None) -> None:
    if seed is None or seed.kind is not FarmInputKind.SEED:
        _invalid("seed_not_found")
    assert seed is not None
    # Archived seed stays where it was chosen, but is not chosen anew.
    if seed.archived_at is not None and (entry is None or entry.seed_id != seed.id):
        _invalid("seed_archived")
    if seed.land_use_code is not None and seed.land_use_code != edit.land_use_code:
        _invalid("seed_not_for_land_use")


def _crop_plan(db: Session, membership: Membership, year: int) -> CropPlanOut:
    farm_id = membership.farm_id
    rows = db.execute(
        select(CropPlanEntry, FarmInput)
        .join(Plot, CropPlanEntry.plot_id == Plot.id)
        .join(Field, Plot.field_id == Field.id)
        .outerjoin(FarmInput, CropPlanEntry.seed_id == FarmInput.id)
        .where(Field.farm_id == farm_id, Field.harvest_year == year)
        .order_by(CropPlanEntry.plot_id, CropPlanEntry.harvest_year)
    ).all()
    seeds = db.scalars(
        select(FarmInput)
        .where(
            FarmInput.farm_id == farm_id,
            FarmInput.kind == FarmInputKind.SEED,
            FarmInput.archived_at.is_(None),
        )
        .order_by(FarmInput.name)
    )
    rotations = list(
        db.scalars(
            select(StandardRotation)
            .where(StandardRotation.farm_id == farm_id)
            .order_by(StandardRotation.position, StandardRotation.name)
        )
    )
    history = History.load(db, farm_id)
    years = [year + offset for offset in range(1, PLAN_YEARS + 1)]
    planned: dict[uuid.UUID, dict[int, str]] = {}
    planned_seeds: dict[tuple[uuid.UUID, int], uuid.UUID] = {}
    for entry, _ in rows:
        planned.setdefault(entry.plot_id, {})[entry.harvest_year] = entry.land_use_code
        if entry.seed_id:
            planned_seeds[entry.plot_id, entry.harvest_year] = entry.seed_id
    plots = db.execute(
        select(Plot.id, Plot.standard_rotation_id)
        .join(Field, Plot.field_id == Field.id)
        .where(Field.farm_id == farm_id, Field.harvest_year == year)
    ).all()
    suggested = _suggestions(plots, rotations, history, years, planned)
    return CropPlanOut(
        harvest_year=year,
        years=years,
        locked=is_locked(db, farm_id, year),
        can_edit=bool(decide(Actor(membership.user_id, membership.role), Action.EDIT_PLAN)),
        entries=[
            CropPlanEntryOut(
                plot_id=entry.plot_id,
                harvest_year=entry.harvest_year,
                land_use_code=entry.land_use_code,
                land_use_name=entry.land_use_name,
                seed=SeedRef(id=seed.id, name=seed.name, variety=seed.variety) if seed else None,
            )
            for entry, seed in rows
        ],
        suggestions=suggested,
        notes=_notes(
            plots,
            history,
            years,
            planned,
            suggested,
            crop_values.load(db, farm_id),
            planned_seeds,
        ),
        rotations=[rotation_out(rotation) for rotation in rotations],
        assignments=[
            RotationAssignment(plot_id=plot_id, standard_rotation_id=rotation_id)
            for plot_id, rotation_id in plots
            if rotation_id is not None
        ],
        successors={
            code: [
                SuccessorCount(code=later, count=count)
                for later, count in suggestions.frequent_successors(history.successors, code)
            ]
            for code in history.successors
        },
        seeds=[
            SeedOption(
                id=seed.id, name=seed.name, variety=seed.variety, land_use_code=seed.land_use_code
            )
            for seed in seeds
        ],
    )


def _suggestions(
    plots: Sequence[tuple[uuid.UUID, uuid.UUID | None]],
    rotations: list[StandardRotation],
    history: History,
    years: list[int],
    planned: dict[uuid.UUID, dict[int, str]],
) -> list[SuggestionOut]:
    by_id = {
        rotation.id: suggestions.Rotation(
            str(rotation.id), rotation.name, tuple(rotation.land_use_codes)
        )
        for rotation in rotations
    }
    default = next((by_id[r.id] for r in rotations if r.is_default), None)
    names = land_use_names()
    result: list[SuggestionOut] = []
    for plot_id, rotation_id in plots:
        rotation = by_id.get(rotation_id) if rotation_id else default
        for suggestion in suggestions.suggest(
            history.sequence(plot_id),
            years,
            planned.get(plot_id, {}),
            rotation,
            history.successors,
        ):
            origin = suggestion.origin
            result.append(
                SuggestionOut(
                    plot_id=plot_id,
                    harvest_year=suggestion.harvest_year,
                    land_use_code=suggestion.land_use_code,
                    land_use_name=names.get(suggestion.land_use_code, suggestion.land_use_code),
                    origin=RotationOrigin(
                        rotation_id=uuid.UUID(origin.rotation_id),
                        rotation_name=origin.rotation_name,
                        position=origin.position,
                    )
                    if isinstance(origin, suggestions.FromRotation)
                    else SuccessorOrigin(
                        after_code=origin.after,
                        after_name=names.get(origin.after, origin.after),
                        count=origin.count,
                    ),
                )
            )
    return result


def _notes(
    plots: Sequence[tuple[uuid.UUID, uuid.UUID | None]],
    history: History,
    years: list[int],
    planned: dict[uuid.UUID, dict[int, str]],
    suggested: list[SuggestionOut],
    farm_values: crop_values.FarmValues,
    planned_seeds: dict[tuple[uuid.UUID, int], uuid.UUID],
) -> list[RotationBreakNote | RotationNote]:
    """The notes for every planned or suggested cell; earlier plan years count as grown."""
    known = rotation_knowledge.knowledge()
    by_cell = {(s.plot_id, s.harvest_year): s.land_use_code for s in suggested}
    result: list[RotationBreakNote | RotationNote] = []
    for plot_id, _ in plots:
        dated = history.dated(plot_id)
        for year in years:
            code = planned.get(plot_id, {}).get(year) or by_cell.get((plot_id, year))
            if code is None:
                continue
            own = farm_values.for_code(known, code, planned_seeds.get((plot_id, year)))
            for note in rotation_knowledge.notes_for(
                known,
                dated,
                year,
                code,
                break_years=own.break_years,
            ):
                result.append(_note_out(known, plot_id, year, note))
            dated.append((year, code))
    return result


def _note_out(
    known: rotation_knowledge.Knowledge,
    plot_id: uuid.UUID,
    year: int,
    note: rotation_knowledge.Note,
) -> RotationBreakNote | RotationNote:
    ref = note_source(known, note.rule.source_id, note.rule.ref)
    if isinstance(note, rotation_knowledge.BreakNote):
        return RotationBreakNote(
            plot_id=plot_id,
            harvest_year=year,
            name_de=note.rule.name_de,
            name_en=note.rule.name_en,
            min_years_between=note.rule.min_years_between,
            max_years_between=note.rule.max_years_between,
            last_year=note.last_year,
            source=ref,
        )
    return RotationNote(
        plot_id=plot_id,
        harvest_year=year,
        text_de=note.rule.text_de,
        text_en=note.rule.text_en,
        source=ref,
    )


def is_locked(db: Session, farm_id: uuid.UUID, year: int) -> bool:
    return db.get(HarvestYearLock, (farm_id, year)) is not None


def _invalid(code: str) -> None:
    raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=code)
