"""A Farm's Crop Values per crop and per seed (variety), over the reference data."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from pydantic import Field as PydanticField
from sqlalchemy import select
from sqlalchemy.orm import Session

from cropstar_api import crop_values, rotation_knowledge
from cropstar_api.db import Db
from cropstar_api.farm_history import History
from cropstar_api.farms import FarmMembership
from cropstar_api.models import CropValue, FarmInput, FarmInputKind, Membership
from cropstar_api.policy import Action, Actor, decide
from cropstar_api.routes.note_sources import NoteSource, note_source

router = APIRouter(prefix="/farms/{farm_id}/crop-values", tags=["crop values"])


class OwnValues(BaseModel):
    """The Farm's own values; null inherits (from the crop, else from the reference data)."""

    break_years: int | None = PydanticField(default=None, ge=0, le=30)
    n_effect_kg_ha: Decimal | None = PydanticField(
        default=None, ge=0, le=300, max_digits=4, decimal_places=1
    )
    gross_margin_eur_ha: Decimal | None = PydanticField(
        default=None, ge=-10000, le=100000, max_digits=8, decimal_places=2
    )


class OwnValuesOut(BaseModel):
    break_years: int | None
    n_effect_kg_ha: float | None
    gross_margin_eur_ha: float | None


class ReferenceOut(BaseModel):
    """What the reference data says; a value without source is absent."""

    break_min: int | None
    break_max: int | None
    break_source: NoteSource | None
    n_min: float | None
    n_max: float | None
    n_source: NoteSource | None
    margin: float | None
    margin_source: NoteSource | None


class SeedValuesOut(BaseModel):
    seed_id: uuid.UUID
    name: str
    variety: str | None
    own: OwnValuesOut


class CropValuesOut(BaseModel):
    key: str
    name_de: str
    name_en: str
    # Whether the Farm has grown it in any Harvest Year.
    grown: bool
    # The Land Use a new variety of the crop is for: the one the Farm grew most.
    land_use_code: str | None
    reference: ReferenceOut
    own: OwnValuesOut
    seeds: list[SeedValuesOut]


class OwnValuesBody(OwnValues):
    # A seed (variety) of the crop; without it, the values are the crop's.
    seed_id: uuid.UUID | None = None


@router.get("", operation_id="listCropValues")
def list_crop_values(membership: FarmMembership, db: Db) -> list[CropValuesOut]:
    return _values(db, membership.farm_id)


@router.put("/{key}", operation_id="setCropValues")
def set_crop_values(
    key: str, body: OwnValuesBody, membership: FarmMembership, db: Db
) -> CropValuesOut:
    """Sets the Farm's own values of a crop or one of its seeds; all null removes them."""
    _require_writer(membership)
    known = rotation_knowledge.knowledge()
    if key not in known.values:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="crop_not_found")
    if body.seed_id is not None:
        seed = db.get(FarmInput, body.seed_id)
        if (
            seed is None
            or seed.farm_id != membership.farm_id
            or seed.kind is not FarmInputKind.SEED
            or known.value_key(seed.land_use_code or "") != key
        ):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="seed_not_for_crop")
    row = db.scalars(
        select(CropValue).where(
            CropValue.farm_id == membership.farm_id,
            CropValue.crop == key,
            CropValue.seed_id.is_not_distinct_from(body.seed_id),
        )
    ).one_or_none()
    values = body.model_dump(exclude={"seed_id"})
    if all(value is None for value in values.values()):
        if row is not None:
            db.delete(row)
    else:
        if row is None:
            row = CropValue(farm_id=membership.farm_id, crop=key, seed_id=body.seed_id)
            db.add(row)
        for name, value in values.items():
            setattr(row, name, value)
        row.updated_at = datetime.now(UTC)
    db.flush()
    return next(v for v in _values(db, membership.farm_id) if v.key == key)


def _values(db: Session, farm_id: uuid.UUID) -> list[CropValuesOut]:
    known = rotation_knowledge.knowledge()
    farm = crop_values.load(db, farm_id)
    codes_of: dict[str, list[str]] = {}
    for code in known.crop_of:
        codes_of.setdefault(known.value_key(code) or "", []).append(code)
    grown = History.load(db, farm_id).years_grown
    seeds: dict[str, list[FarmInput]] = {}
    for seed in db.scalars(
        select(FarmInput)
        .where(
            FarmInput.farm_id == farm_id,
            FarmInput.kind == FarmInputKind.SEED,
            FarmInput.archived_at.is_(None),
        )
        .order_by(FarmInput.name)
    ):
        key = known.value_key(seed.land_use_code or "")
        if key:
            seeds.setdefault(key, []).append(seed)

    def source(source_id: str | None, ref: str) -> NoteSource | None:
        return note_source(known, source_id, ref) if source_id else None

    result = []
    for key, ref in known.values.items():
        codes = codes_of.get(key, [])
        crop = known.crop_of.get(codes[0]) if codes else None
        break_rule = known.breaks.get(crop) if crop else None
        result.append(
            CropValuesOut(
                key=key,
                name_de=ref.name_de,
                name_en=ref.name_en,
                grown=any(code in grown for code in codes),
                land_use_code=max(codes, key=lambda code: grown[code], default=None),
                reference=ReferenceOut(
                    break_min=break_rule.min_years_between if break_rule else None,
                    break_max=break_rule.max_years_between if break_rule else None,
                    break_source=source(break_rule.source_id, break_rule.ref)
                    if break_rule
                    else None,
                    n_min=ref.n_min,
                    n_max=ref.n_max,
                    n_source=source(ref.n_source_id, ref.n_ref),
                    margin=None if ref.margin is None else float(ref.margin),
                    margin_source=source(ref.margin_source_id, ref.margin_ref),
                ),
                own=_own_out(farm.crops.get(key)),
                seeds=[
                    SeedValuesOut(
                        seed_id=seed.id,
                        name=seed.name,
                        variety=seed.variety,
                        own=_own_out(farm.seeds.get(seed.id)),
                    )
                    for seed in seeds.get(key, [])
                ],
            )
        )
    return sorted(result, key=lambda v: v.name_de)


def _own_out(own: crop_values.Override | None) -> OwnValuesOut:
    own = own or crop_values.Override()
    return OwnValuesOut(
        break_years=own.break_years,
        n_effect_kg_ha=None if own.n_effect_kg_ha is None else float(own.n_effect_kg_ha),
        gross_margin_eur_ha=None
        if own.gross_margin_eur_ha is None
        else float(own.gross_margin_eur_ha),
    )


def _require_writer(membership: Membership) -> None:
    decision = decide(Actor(membership.user_id, membership.role), Action.MANAGE_FARM_INPUTS)
    if not decision:
        assert decision.denial is not None
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=decision.denial.value)
