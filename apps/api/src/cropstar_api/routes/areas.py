"""Fields and Plots per Harvest Year, as GeoJSON in WGS84."""

import json
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, StringConstraints
from pydantic import Field as PydanticField
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session as DbSession

from cropstar_api import plot_lineage
from cropstar_api.active_land_uses import is_active
from cropstar_api.db import Db
from cropstar_api.farms import FarmMembership
from cropstar_api.fertilisation_rules import (
    VARIANT_CROPS,
    YieldLevel,
    known_predecessor_classes,
    land_use_variant,
)
from cropstar_api.field_balance import CoverCropCredit
from cropstar_api.geometry import to_wgs84_geojson
from cropstar_api.land_use import LandUseCategory, land_use_category
from cropstar_api.models import (
    AreaSource,
    Farm,
    Field,
    HarvestYearLock,
    Membership,
    Plot,
)
from cropstar_api.policy import Action, Actor, decide

router = APIRouter(prefix="/farms/{farm_id}", tags=["areas"])

HarvestYear = Annotated[int, Query(ge=1990, le=2200)]
Position = tuple[float, float]


class MultiPolygon(BaseModel):
    type: Literal["MultiPolygon"]
    coordinates: list[list[list[Position]]]


class AreaProvenance(BaseModel):
    """Where the geometry came from and when it arrived."""

    source: AreaSource
    imported_at: datetime
    # For borrowed geometry: the Harvest Year it comes from.
    borrowed_from_year: int | None


class FieldRef(BaseModel):
    id: uuid.UUID
    number: int
    name: str | None
    # Cadastral municipality (Katastralgemeinde) number, when entered.
    kg_number: int | None
    ackerzahl: int | None


class FieldProperties(BaseModel):
    id: uuid.UUID
    harvest_year: int
    number: int
    name: str | None
    land_use_code: str
    land_use_name: str
    declared_area_ha: float
    plot_count: int
    kg_number: int | None
    ackerzahl: int | None
    provenance: AreaProvenance


class FieldFeature(BaseModel):
    type: Literal["Feature"] = "Feature"
    id: uuid.UUID
    # Null when the geometry is not known (source "none").
    geometry: MultiPolygon | None
    properties: FieldProperties


class FieldCollection(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[FieldFeature]


class PlotProperties(BaseModel):
    id: uuid.UUID
    harvest_year: int
    number: int
    name: str | None
    land_use_code: str
    land_use_name: str
    land_use_category: LandUseCategory
    declared_area_ha: float
    # Whether the Farm counts the Land Use as active.
    active: bool
    field: FieldRef
    provenance: AreaProvenance


class PlotFeature(BaseModel):
    type: Literal["Feature"] = "Feature"
    id: uuid.UUID
    geometry: MultiPolygon | None
    properties: PlotProperties


class PlotCollection(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[PlotFeature]


@router.get("/fields", operation_id="listFields")
def list_fields(membership: FarmMembership, db: Db, harvest_year: HarvestYear) -> FieldCollection:
    plot_count = select(func.count(Plot.id)).where(Plot.field_id == Field.id).scalar_subquery()
    rows = db.execute(
        select(Field, to_wgs84_geojson(Field.geometry), plot_count)
        .where(Field.farm_id == membership.farm_id, Field.harvest_year == harvest_year)
        .order_by(Field.number)
    ).all()
    return FieldCollection(
        features=[
            FieldFeature(
                id=field.id,
                geometry=parse_geometry(geometry),
                properties=FieldProperties(
                    id=field.id,
                    harvest_year=field.harvest_year,
                    number=field.number,
                    name=field.name,
                    land_use_code=field.land_use_code,
                    land_use_name=field.land_use_name,
                    declared_area_ha=float(field.declared_area_ha),
                    plot_count=count,
                    kg_number=field.kg_number,
                    ackerzahl=field.ackerzahl,
                    provenance=_provenance(field),
                ),
            )
            for field, geometry, count in rows
        ]
    )


class FieldDetails(BaseModel):
    """Facts about a Field the reports need beyond what AMA declares. Only the fields sent are
    changed; null clears one."""

    # Katastralgemeinde number, 1 to 99999.
    kg_number: int | None = PydanticField(default=None, ge=1, le=99999)
    # Average Ackerzahl of the Field, 1 to 100.
    ackerzahl: int | None = PydanticField(default=None, ge=1, le=100)


@router.patch("/fields/{field_id}", operation_id="updateFieldDetails")
def update_field_details(
    field_id: uuid.UUID, body: FieldDetails, membership: FarmMembership, db: Db
) -> FieldRef:
    """Admins set the Field's cadastral municipality and Ackerzahl; not in a Locked Harvest
    Year."""
    _require_area_details(membership)
    field = db.get(Field, field_id)
    if field is None or field.farm_id != membership.farm_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="field_not_found")
    _require_unlocked(db, field)
    for name in body.model_fields_set:
        setattr(field, name, getattr(body, name))
    return _field_ref(field)


class PlotFertilisation(BaseModel):
    """What the fertiliser report needs about a Plot and cannot derive. Only the fields sent are
    changed; null clears one."""

    # A chosen yield level instead of the one the yield gives; counts only with a reason.
    yield_level: YieldLevel | None = None
    yield_level_reason: Annotated[
        str | None, StringConstraints(strip_whitespace=True, max_length=500)
    ] = None
    # The NAPV crop where the Land Use leaves it open, e.g. "sommerbraugerste".
    crop_variant: str | None = None
    # A predecessor credit class of NAPV Anlage 3 Abschn. III, e.g. "gruenbrache_mehrj_10_60".
    predecessor_class: str | None = None
    # Soy, pea, bean: footnote 1 applies (not inoculated, poor nodulation, first cultivation).
    legume_cap_condition: bool = False
    # A cap for a crop the NAPV does not list; counts only with its source.
    cap_kg_n_per_ha: Decimal | None = PydanticField(
        default=None, ge=0, le=500, max_digits=4, decimal_places=1
    )
    cap_source: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=500)] = (
        None
    )
    fertilisation_note: Annotated[
        str | None, StringConstraints(strip_whitespace=True, max_length=5000)
    ] = None
    # ÖPUL 16: the N carried over from the year before, where Cropstar cannot compute it.
    starting_carry: Decimal | None = PydanticField(
        default=None, ge=0, le=100, max_digits=4, decimal_places=1
    )
    # The legume share and use of a cover crop before the main crop.
    cover_crop_credit: CoverCropCredit | None = None
    # For the Planned Balance while no harvest is recorded.
    expected_yield_t_per_ha: Decimal | None = PydanticField(
        default=None, ge=0, le=500, max_digits=5, decimal_places=2
    )


class PlotFertilisationOut(PlotFertilisation):
    plot_id: uuid.UUID


_HIGH = {YieldLevel.HIGH1, YieldLevel.HIGH2, YieldLevel.HIGH3}


@router.patch("/plots/{plot_id}/fertilisation", operation_id="updatePlotFertilisation")
def update_plot_fertilisation(
    plot_id: uuid.UUID, body: PlotFertilisation, membership: FarmMembership, db: Db
) -> PlotFertilisationOut:
    """Admins state what the report cannot derive for a Plot; not in a Locked Harvest Year."""
    _require_area_details(membership)
    row = db.execute(
        select(Plot, Field)
        .join(Field, Plot.field_id == Field.id)
        .where(Plot.id == plot_id, Field.farm_id == membership.farm_id)
    ).one_or_none()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="plot_not_found")
    plot, field = row
    _require_unlocked(db, field)
    state = plot_fertilisation_out(plot).model_dump() | {
        name: getattr(body, name) for name in body.model_fields_set
    }
    for name in ("yield_level_reason", "cap_source", "fertilisation_note"):
        state[name] = state[name] or None
    _check_fertilisation(state, plot, field)
    for name, value in state.items():
        if name != "plot_id":
            setattr(plot, name, value)
    return plot_fertilisation_out(plot)


def plot_fertilisation_out(plot: Plot) -> PlotFertilisationOut:
    return PlotFertilisationOut(
        plot_id=plot.id,
        yield_level=YieldLevel(plot.yield_level) if plot.yield_level else None,
        yield_level_reason=plot.yield_level_reason,
        crop_variant=plot.crop_variant,
        predecessor_class=plot.predecessor_class,
        legume_cap_condition=plot.legume_cap_condition,
        cap_kg_n_per_ha=plot.cap_kg_n_per_ha,
        cap_source=plot.cap_source,
        fertilisation_note=plot.fertilisation_note,
        starting_carry=plot.starting_carry,
        cover_crop_credit=CoverCropCredit(plot.cover_crop_credit)
        if plot.cover_crop_credit
        else None,
        expected_yield_t_per_ha=plot.expected_yield_t_per_ha,
    )


def _check_fertilisation(state: dict[str, Any], plot: Plot, field: Field) -> None:
    level = state["yield_level"]
    if level is not None and YieldLevel(level) in _HIGH and (field.ackerzahl or 100) < 30:
        _invalid("high_yield_level_below_ackerzahl_30")
    variant = state["crop_variant"]
    if variant is not None:
        choice = land_use_variant(plot.land_use_code)
        if choice is None or variant not in VARIANT_CROPS[choice]:
            _invalid("crop_variant_not_for_land_use")
    if (
        state["predecessor_class"] is not None
        and state["predecessor_class"] not in known_predecessor_classes()
    ):
        _invalid("unknown_predecessor_class")


def _invalid(code: str) -> None:
    raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=code)


def _require_area_details(membership: Membership) -> None:
    decision = decide(Actor(membership.user_id, membership.role), Action.EDIT_AREA_DETAILS)
    if not decision:
        assert decision.denial is not None
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=decision.denial.value)


def _require_unlocked(db: DbSession, field: Field) -> None:
    if db.get(HarvestYearLock, (field.farm_id, field.harvest_year)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="harvest_year_locked")


def _field_ref(field: Field) -> FieldRef:
    return FieldRef(
        id=field.id,
        number=field.number,
        name=field.name,
        kg_number=field.kg_number,
        ackerzahl=field.ackerzahl,
    )


@router.get("/plots", operation_id="listPlots")
def list_plots(membership: FarmMembership, db: Db, harvest_year: HarvestYear) -> PlotCollection:
    rows = db.execute(
        _plots(membership.farm_id)
        .where(Field.harvest_year == harvest_year)
        .order_by(Field.number, Plot.number)
    ).all()
    activity = _activity(db, membership.farm_id)
    return PlotCollection(
        features=[_plot_feature(plot, field, geo, activity) for plot, field, geo in rows]
    )


@router.get("/plots/{plot_id}", operation_id="getPlot")
def read_plot(membership: FarmMembership, db: Db, plot_id: uuid.UUID) -> PlotFeature:
    row = db.execute(_plots(membership.farm_id).where(Plot.id == plot_id)).one_or_none()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="plot_not_found")
    plot, field, geometry = row
    return _plot_feature(plot, field, geometry, _activity(db, membership.farm_id))


class EarlierPlotOut(BaseModel):
    """A Plot of an earlier Harvest Year on the same ground."""

    id: uuid.UUID
    harvest_year: int
    field_number: int
    plot_number: int
    land_use_code: str
    land_use_name: str
    land_use_category: LandUseCategory
    # Share of the asking Plot's area this earlier Plot covers, from 0 to 1.
    overlap: float


@router.get("/plots/{plot_id}/lineage", operation_id="getPlotLineage")
def read_plot_lineage(
    membership: FarmMembership, db: Db, plot_id: uuid.UUID
) -> list[EarlierPlotOut]:
    """The Plot's Predecessors and theirs, back through all earlier Harvest Years, newest year
    first. Within a year, the Plot covering most of this one comes first."""
    return [
        EarlierPlotOut(
            id=p.id,
            harvest_year=p.harvest_year,
            field_number=p.field_number,
            plot_number=p.plot_number,
            land_use_code=p.land_use_code,
            land_use_name=p.land_use_name,
            land_use_category=land_use_category(p.land_use_code),
            overlap=p.overlap,
        )
        for p in plot_lineage.lineage(db, membership.farm_id, plot_id)
    ]


def _plots(farm_id: uuid.UUID) -> Select[Plot, Field, str | None]:
    return (
        select(Plot, Field, to_wgs84_geojson(Plot.geometry))
        .join(Field, Plot.field_id == Field.id)
        .where(Field.farm_id == farm_id)
    )


def parse_geometry(geojson: str | None) -> MultiPolygon | None:
    return None if geojson is None else MultiPolygon.model_validate(json.loads(geojson))


def _activity(db: DbSession, farm_id: uuid.UUID) -> dict[str, bool]:
    return db.get_one(Farm, farm_id).land_use_activity


def _plot_feature(
    plot: Plot, field: Field, geometry: str | None, activity: dict[str, bool]
) -> PlotFeature:
    return PlotFeature(
        id=plot.id,
        geometry=parse_geometry(geometry),
        properties=PlotProperties(
            id=plot.id,
            harvest_year=field.harvest_year,
            number=plot.number,
            name=plot.name,
            land_use_code=plot.land_use_code,
            land_use_name=plot.land_use_name,
            land_use_category=land_use_category(plot.land_use_code),
            declared_area_ha=float(plot.declared_area_ha),
            active=is_active(plot.land_use_code, activity),
            field=_field_ref(field),
            provenance=_provenance(plot),
        ),
    )


def _provenance(area: Field | Plot) -> AreaProvenance:
    return AreaProvenance(
        source=area.geometry_source,
        imported_at=area.imported_at,
        borrowed_from_year=area.borrowed_from_year,
    )
