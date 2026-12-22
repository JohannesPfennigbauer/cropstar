"""A Farm's Standard Rotations: kept by Admins, read by every member."""

import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, StringConstraints
from pydantic import Field as PydanticField
from sqlalchemy import select
from sqlalchemy.orm import Session

from cropstar_api import crop_values, rotation_insight, rotation_knowledge
from cropstar_api.db import Db
from cropstar_api.farm_history import History
from cropstar_api.farms import FarmMembership
from cropstar_api.land_use import land_use_names
from cropstar_api.models import Membership, StandardRotation
from cropstar_api.policy import Action, Actor, decide
from cropstar_api.routes.note_sources import NoteSource, note_source

router = APIRouter(prefix="/farms/{farm_id}/standard-rotations", tags=["standard rotations"])

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Codes = Annotated[list[str], PydanticField(min_length=1, max_length=20)]


class RotationLandUse(BaseModel):
    code: str
    name: str


class StandardRotationOut(BaseModel):
    id: uuid.UUID
    name: str
    land_uses: list[RotationLandUse]
    is_default: bool


class StandardRotationBody(BaseModel):
    name: Name
    land_use_codes: Codes
    is_default: bool = False


class StandardRotationPatch(BaseModel):
    """Only the fields sent are changed."""

    name: Name | None = None
    land_use_codes: Codes | None = None
    # Only true is accepted: another rotation becomes the default by being chosen.
    is_default: bool | None = None


class RotationOrder(BaseModel):
    ids: list[uuid.UUID]


@router.get("", operation_id="listStandardRotations")
def list_rotations(membership: FarmMembership, db: Db) -> list[StandardRotationOut]:
    return [rotation_out(rotation) for rotation in _rotations(db, membership.farm_id)]


@router.post("", status_code=status.HTTP_201_CREATED, operation_id="createStandardRotation")
def create_rotation(
    body: StandardRotationBody, membership: FarmMembership, db: Db
) -> StandardRotationOut:
    _require_admin(membership)
    rotations = _rotations(db, membership.farm_id)
    _check(rotations, body.name, body.land_use_codes)
    rotation = StandardRotation(
        farm_id=membership.farm_id,
        name=body.name,
        position=len(rotations),
        land_use_codes=body.land_use_codes,
        # The first rotation is the default; there is always one when any exist.
        is_default=body.is_default or not rotations,
        updated_at=datetime.now(UTC),
    )
    db.add(rotation)
    if rotation.is_default:
        _unset_other_defaults(rotations, rotation)
    db.flush()
    return rotation_out(rotation)


@router.patch("/{rotation_id}", operation_id="updateStandardRotation")
def update_rotation(
    rotation_id: uuid.UUID, body: StandardRotationPatch, membership: FarmMembership, db: Db
) -> StandardRotationOut:
    _require_admin(membership)
    rotations = _rotations(db, membership.farm_id)
    rotation = _find(rotations, rotation_id)
    others = [r for r in rotations if r.id != rotation.id]
    _check(
        others,
        body.name if body.name is not None else rotation.name,
        body.land_use_codes if body.land_use_codes is not None else rotation.land_use_codes,
    )
    if body.is_default is False:
        _invalid("choose_another_default")
    if body.name is not None:
        rotation.name = body.name
    if body.land_use_codes is not None:
        rotation.land_use_codes = body.land_use_codes
    if body.is_default:
        rotation.is_default = True
        _unset_other_defaults(rotations, rotation)
    rotation.updated_at = datetime.now(UTC)
    return rotation_out(rotation)


@router.delete(
    "/{rotation_id}", status_code=status.HTTP_204_NO_CONTENT, operation_id="deleteStandardRotation"
)
def delete_rotation(rotation_id: uuid.UUID, membership: FarmMembership, db: Db) -> None:
    """Plots that followed it follow the default again; if it was the default, the first of
    the others becomes the default."""
    _require_admin(membership)
    rotations = _rotations(db, membership.farm_id)
    rotation = _find(rotations, rotation_id)
    db.delete(rotation)
    remaining = [r for r in rotations if r.id != rotation.id]
    for position, other in enumerate(remaining):
        other.position = position
    if rotation.is_default and remaining:
        remaining[0].is_default = True


@router.put("/order", operation_id="orderStandardRotations")
def order_rotations(
    body: RotationOrder, membership: FarmMembership, db: Db
) -> list[StandardRotationOut]:
    """Sets the order the rotations are listed in; every rotation exactly once."""
    _require_admin(membership)
    rotations = _rotations(db, membership.farm_id)
    if sorted(body.ids) != sorted(r.id for r in rotations):
        _invalid("order_must_list_every_rotation")
    by_id = {r.id: r for r in rotations}
    for position, rotation_id in enumerate(body.ids):
        by_id[rotation_id].position = position
    db.flush()
    return [rotation_out(rotation) for rotation in _rotations(db, membership.farm_id)]


# ── The year-by-year editor ──────────────────────────────────────────────


class InsightBody(BaseModel):
    """The rotation being edited and the year a crop is being chosen for."""

    land_use_codes: Annotated[list[str], PydanticField(max_length=20)]
    position: Annotated[int, PydanticField(ge=0, le=20)]
    # Also offer crops the Farm has not grown.
    include_new: bool = False


class FollowedReason(BaseModel):
    kind: Literal["followed"] = "followed"
    after_name: str
    count: int


class GrownReason(BaseModel):
    kind: Literal["grown"] = "grown"
    years: int


class NewReason(BaseModel):
    kind: Literal["new"] = "new"


class CropFacts(BaseModel):
    """The Crop Values of a Land Use; a value without source is absent."""

    n_min: float | None
    n_max: float | None
    n_source: NoteSource | None
    margin: float | None
    margin_source: NoteSource | None


class YearBreakNote(BaseModel):
    kind: Literal["rotation_break"] = "rotation_break"
    name_de: str
    name_en: str
    min_years_between: int
    max_years_between: int
    # Harvest Years between the last time and this one.
    between: int
    source: NoteSource


class YearRotationNote(BaseModel):
    kind: Literal["rotation_note"] = "rotation_note"
    text_de: str
    text_en: str
    source: NoteSource


YearNote = Annotated[YearBreakNote | YearRotationNote, PydanticField(discriminator="kind")]


class CandidateOut(BaseModel):
    code: str
    name: str
    reason: FollowedReason | GrownReason | NewReason = PydanticField(discriminator="kind")
    facts: CropFacts
    notes: list[YearNote]


class RotationYearOut(BaseModel):
    code: str
    name: str
    facts: CropFacts
    notes: list[YearNote]


class MarginSummaryOut(BaseModel):
    average: float | None
    known: int
    count: int


class InsightOut(BaseModel):
    # In the order to offer them: by habit, never by value.
    candidates: list[CandidateOut]
    years: list[RotationYearOut]
    margin: MarginSummaryOut


@router.post("/insight", operation_id="getRotationInsight")
def read_insight(body: InsightBody, membership: FarmMembership, db: Db) -> InsightOut:
    """The crops to offer for one year of a rotation, and what the rotation implies."""
    names = land_use_names()
    codes = body.land_use_codes
    if any(code not in names for code in codes):
        _invalid("unknown_land_use")
    if body.position > len(codes):
        _invalid("position_outside_rotation")
    known = rotation_knowledge.knowledge()
    values = crop_values.load(db, membership.farm_id)
    history = History.load(db, membership.farm_id)
    previous = codes[body.position - 1] if body.position else (codes[-1] if codes else None)
    offered = rotation_insight.candidates(
        previous,
        history.years_grown,
        history.successors,
        known,
        names,
        include_new=body.include_new,
    )

    def facts(code: str) -> CropFacts:
        found = rotation_insight.facts(known, values, code)

        def source(at: tuple[str, str] | None) -> NoteSource | None:
            return note_source(known, *at) if at else None

        return CropFacts(
            n_min=None if found.n_min is None else float(found.n_min),
            n_max=None if found.n_max is None else float(found.n_max),
            n_source=source(found.n_source),
            margin=None if found.margin is None else float(found.margin),
            margin_source=source(found.margin_source),
        )

    def notes(position: int, code: str) -> list[YearBreakNote | YearRotationNote]:
        result: list[YearBreakNote | YearRotationNote] = []
        for placed in rotation_insight.step_notes(known, values, codes, position, code):
            note = placed.note
            source = note_source(known, note.rule.source_id, note.rule.ref)
            if isinstance(note, rotation_knowledge.BreakNote):
                result.append(
                    YearBreakNote(
                        name_de=note.rule.name_de,
                        name_en=note.rule.name_en,
                        min_years_between=note.rule.min_years_between,
                        max_years_between=note.rule.max_years_between,
                        between=placed.between or 0,
                        source=source,
                    )
                )
            else:
                result.append(
                    YearRotationNote(
                        text_de=note.rule.text_de, text_en=note.rule.text_en, source=source
                    )
                )
        return result

    summary = rotation_insight.margin_summary(known, values, codes)
    return InsightOut(
        candidates=[
            CandidateOut(
                code=code,
                name=names[code],
                reason=FollowedReason(after_name=names.get(r.after, r.after), count=r.count)
                if isinstance(r, rotation_insight.Followed)
                else GrownReason(years=r.years)
                if isinstance(r, rotation_insight.Grown)
                else NewReason(),
                facts=facts(code),
                notes=notes(body.position, code),
            )
            for code, r in offered
        ],
        years=[
            RotationYearOut(code=code, name=names[code], facts=facts(code), notes=notes(i, code))
            for i, code in enumerate(codes)
        ],
        margin=MarginSummaryOut(
            average=None if summary.average is None else float(summary.average),
            known=summary.known,
            count=summary.count,
        ),
    )


def rotation_out(rotation: StandardRotation) -> StandardRotationOut:
    names = land_use_names()
    return StandardRotationOut(
        id=rotation.id,
        name=rotation.name,
        land_uses=[
            RotationLandUse(code=code, name=names.get(code, code))
            for code in rotation.land_use_codes
        ],
        is_default=rotation.is_default,
    )


def _rotations(db: Session, farm_id: uuid.UUID) -> list[StandardRotation]:
    return list(
        db.scalars(
            select(StandardRotation)
            .where(StandardRotation.farm_id == farm_id)
            .order_by(StandardRotation.position, StandardRotation.name)
        )
    )


def _find(rotations: list[StandardRotation], rotation_id: uuid.UUID) -> StandardRotation:
    for rotation in rotations:
        if rotation.id == rotation_id:
            return rotation
    raise HTTPException(status.HTTP_404_NOT_FOUND, detail="standard_rotation_not_found")


def _check(others: list[StandardRotation], name: str, codes: list[str]) -> None:
    if any(other.name.casefold() == name.casefold() for other in others):
        _invalid("name_taken")
    names = land_use_names()
    if any(code not in names for code in codes):
        _invalid("unknown_land_use")


def _unset_other_defaults(rotations: list[StandardRotation], default: StandardRotation) -> None:
    for other in rotations:
        if other is not default:
            other.is_default = False


def _require_admin(membership: Membership) -> None:
    decision = decide(Actor(membership.user_id, membership.role), Action.MANAGE_ROTATIONS)
    if not decision:
        assert decision.denial is not None
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=decision.denial.value)


def _invalid(code: str) -> None:
    raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=code)
