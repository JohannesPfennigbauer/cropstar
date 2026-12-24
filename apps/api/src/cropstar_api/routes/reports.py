"""Reports of a Farm: what an inspection or a support programme asks for."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from cropstar_api import crop_production_log, field_balance, whole_farm
from cropstar_api.active_land_uses import is_active
from cropstar_api.crop_production_log import LogUnit, Missing
from cropstar_api.db import Db
from cropstar_api.farm_year_settings import settings_for
from cropstar_api.farms import FarmMembership
from cropstar_api.fertilisation_rules import (
    VARIANT_CROPS,
    AreaType,
    Citation,
    Limit,
    Rule,
    RuleSet,
    Source,
    Value,
    YieldLevel,
    rules_for,
)
from cropstar_api.fertiliser_report import balance as report_balance
from cropstar_api.land_use import LandUseCategory, land_use_category
from cropstar_api.models import (
    Farm,
    FarmInput,
    FertiliserCategory,
    FertiliserOrigin,
    Field,
    HarvestYearLock,
    ImportBatch,
    ImportKind,
    Membership,
    Operation,
    Plot,
    Task,
    TaskStatus,
)
from cropstar_api.operation_details import FertilisationUnit, HarvestedProduct, from_stored
from cropstar_api.policy import Action, Actor, decide
from cropstar_api.routes.areas import PlotFertilisationOut
from cropstar_api.routes.harvest_years import (
    FarmYearSettingsOut,
    LockOut,
    Year,
    lock_out,
    require_year,
    settings_out,
)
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
    actor = _reader(membership)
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
    lock = db.get(HarvestYearLock, (membership.farm_id, year))
    return CropLogOut(
        harvest_year=year,
        header=_header(db, membership, actor),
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


def _reader(membership: Membership) -> Actor:
    actor = Actor(membership.user_id, membership.role)
    decision = decide(actor, Action.READ_REPORTS)
    if not decision:
        assert decision.denial is not None
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=decision.denial.value)
    return actor


def _header(db: DbSession, membership: Membership, actor: Actor) -> ReportHeader:
    farm = db.get_one(Farm, membership.farm_id)
    identity = bool(decide(actor, Action.READ_FARM_IDENTITY))
    return ReportHeader(
        farm_name=farm.name,
        ama_farm_number=farm.ama_farm_number if identity else None,
        holder_name=farm.holder_name if identity else None,
        street=farm.street if identity else None,
        postcode=farm.postcode if identity else None,
        town=farm.town if identity else None,
        identity_visible=identity,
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


# ── Fertiliser report ───────────────────────────────────────────────────────


class SourceOut(BaseModel):
    id: str
    short: str
    citation: str
    url: str
    retrieved_on: str
    # What is known to be open about this source, e.g. an unchecked amendment.
    note: str


class CitationOut(BaseModel):
    source_id: str
    # Paragraph, annex or table within the source.
    ref: str
    # Remark of the rule, e.g. a footnote or "Auslegung Cropstar".
    note: str | None


class MissingOut(BaseModel):
    what: field_balance.Missing
    # Where to fix it, when it is one Operation, Farm Input or earlier Plot.
    operation_id: uuid.UUID | None
    task_id: uuid.UUID | None
    farm_input_id: uuid.UUID | None
    farm_input_name: str | None
    plot_id: uuid.UUID | None


class FigureOut(BaseModel):
    """kg N per ha (per Plot for the Plot's balance); null when it cannot be assessed."""

    value: float | None
    citation: CitationOut | None
    rule: Rule | None
    # Why there is no value; empty when there is one.
    missing: list[field_balance.Missing]


class BalancePlotOut(BaseModel):
    id: uuid.UUID
    field_id: uuid.UUID
    field_number: int
    field_name: str | None
    number: int
    land_use_code: str
    land_use_name: str
    land_use_category: LandUseCategory
    declared_area_ha: float
    # Whether the Farm counts the Land Use as active.
    active: bool
    kg_number: int | None
    ackerzahl: int | None


class CropOut(BaseModel):
    key: str
    # As the NAPV table names it.
    label: str
    basis: field_balance.CropBasis | None


class HarvestOut(BaseModel):
    """A harvest counted for the balance, with all its Actual Details so it can be edited."""

    operation_id: uuid.UUID
    task_id: uuid.UUID
    performed_on: date | None
    product: HarvestedProduct | None
    note: str | None
    yield_t_per_ha: float | None
    moisture_percent: float | None
    crude_protein_percent: float | None


class PredecessorOut(BaseModel):
    plot_id: uuid.UUID
    harvest_year: int
    field_number: int
    plot_number: int
    land_use_name: str
    # Share of this Plot the Predecessor covers, 0 to 1.
    share: float


class CreditPartOut(BaseModel):
    # Null when the credit was chosen on the Plot.
    predecessor: PredecessorOut | None
    basis: field_balance.CreditBasis
    # The class of the NAPV table, as it reads there.
    label: str | None
    credit: float | None
    citation: CitationOut | None
    dry_matter_t_per_ha: float | None


class AppliedPartOut(BaseModel):
    operation_id: uuid.UUID
    task_id: uuid.UUID
    performed_on: date | None
    farm_input: LogFarmInput | None
    category: FertiliserCategory | None
    amount: float | None
    unit: FertilisationUnit | None
    basis: field_balance.AppliedBasis | None
    # kg N per ha before losses and availability.
    total_n: float | None
    application_loss: float | None
    annual_availability: float | None
    effective_n: float | None
    citation: CitationOut | None


class CarryPartOut(BaseModel):
    predecessor: PredecessorOut
    # The Predecessor's balance of the year before and what of it is carried (kg N/ha).
    balance: float | None
    carried: float | None


class NoticeOut(BaseModel):
    kind: field_balance.NoticeKind
    # The threshold the balance is above (kg N/ha).
    threshold: float
    citation: CitationOut
    # For a carry-over: what the next crop gets (kg N/ha), when known.
    carried: float | None


class DeviationOut(BaseModel):
    kind: field_balance.DeviationKind
    citation: CitationOut


class MatrixCellOut(BaseModel):
    crude_protein_percent: float
    moisture_percent: float


class RemovalDetailOut(BaseModel):
    basis: field_balance.RemovalBasis | None
    factor_kg_n_per_t: float | None
    # The table cell used for wheat and malting barley.
    cell: MatrixCellOut | None


class BalanceRowOut(BaseModel):
    plot: BalancePlotOut
    # Not a crop (e.g. a landscape element): listed, not balanced.
    excluded: bool
    crop: CropOut | None
    land_use_citation: CitationOut | None
    area_type: AreaType | None
    area_citation: CitationOut | None
    yield_t_per_ha: float | None
    moisture_percent: float | None
    crude_protein_percent: float | None
    harvests: list[HarvestOut]
    yield_level: YieldLevel | None
    yield_level_citation: CitationOut | None
    yield_level_basis: field_balance.LevelBasis | None
    # "High" without a known Ackerzahl: only allowed from Ackerzahl 30, not checked.
    yield_level_unverified: bool
    # What the Farm stated on the Plot.
    details: PlotFertilisationOut
    # The crop's cap depends on a yield level.
    has_yield_levels: bool
    # The variant choice the Land Use leaves open, with its options (NAPV crop keys).
    variant_options: list[CropOut]
    # Soy, pea, bean: whether footnote 1 of the cap table can apply.
    legume_condition_applies: bool
    cap: FigureOut
    credit: FigureOut
    credit_parts: list[CreditPartOut]
    # ÖPUL 16: N carried over from the year before; 0 where it does not apply.
    carry: FigureOut
    carry_basis: field_balance.CarryBasis | None
    carry_parts: list[CarryPartOut]
    carry_factor: float | None
    # Threshold and cap (None: no maximum) of the year whose balance is carried, kg N/ha.
    carry_threshold: float | None
    carry_cap: float | None
    # Cap less predecessor credit and carry-over: what may be applied.
    allowed: FigureOut
    applied: FigureOut
    applied_parts: list[AppliedPartOut]
    removal: FigureOut
    removal_detail: RemovalDetailOut
    balance_per_ha: FigureOut
    balance_per_plot: FigureOut
    # kg N per ha applied beyond what was allowed; null when within or not assessable.
    exceeded_by: float | None
    # Consequences the balance has (ÖPUL 16); described, never prescribed.
    notices: list[NoticeOut]
    # Where Cropstar knowingly computes differently from farmdok or common practice, and why.
    deviations: list[DeviationOut]
    missing: list[MissingOut]


class PredecessorClassOut(BaseModel):
    key: str
    # As NAPV Anlage 3 Abschn. III Tab. 1 reads.
    label: str
    credit: float


class AmountOut(BaseModel):
    """kg N on the whole farm; null when it cannot be assessed."""

    kg: float | None
    missing: list[field_balance.Missing]


class OriginAmountOut(BaseModel):
    # Null: the Farm Input states no origin.
    origin: FertiliserOrigin | None
    kg: float


class CategoryLineOut(BaseModel):
    category: FertiliserCategory
    # Counts as Wirtschaftsdünger for the NAPV 170 kg check.
    manure: bool
    # N as the Farm Input states it (ab Lager for manure), by origin.
    by_origin: list[OriginAmountOut]
    ab_lager: float
    # Legal factors; null for other organic fertilisers, which have none.
    application_loss: float | None
    field_applied: float
    annual_availability: float | None
    effective: float
    citation: CitationOut | None


class CheckOut(BaseModel):
    limit: Limit
    kg: float | None
    per_ha: float | None
    limit_kg_n_per_ha: float | None
    result: whole_farm.CheckResult
    exceeded_by: float | None
    citation: CitationOut | None
    missing: list[field_balance.Missing]


class CropCapOut(BaseModel):
    crop_key: str | None
    label: str
    yield_level: YieldLevel | None
    area_ha: float
    plots: int
    # kg N per ha; carry-over and credit area-weighted.
    cap: float | None
    carry: float | None
    credit: float | None
    allowed_kg: float | None
    missing: list[field_balance.Missing]


class FarmDemandOut(BaseModel):
    caps_kg: float | None
    carry_kg: float | None
    credit_kg: float | None
    demand_kg: float | None
    effective_kg: float | None
    # Annually effective N less demand; 0 or below means within.
    balance_kg: float | None
    result: whole_farm.CheckResult
    missing: list[field_balance.Missing]


class MineralUseOut(BaseModel):
    plot_id: uuid.UUID
    field_number: int
    plot_number: int
    land_use_name: str
    operation_id: uuid.UUID
    task_id: uuid.UUID
    performed_on: date | None
    farm_input: LogFarmInput | None
    kg: float


class WholeFarmOut(BaseModel):
    """The whole-farm records of NAPV § 8 Abs. 1, summed from the field balance."""

    area_ha: float
    fertilised_area_ha: float
    lines: list[CategoryLineOut]
    # N from the Farm's own animals (Z 2 a); 0 without animals.
    animal_n: AmountOut
    # Manure taken over under contract (Z 2 b), from what was applied.
    taken_over: AmountOut
    # Manure N ab Lager applied (Z 2 c).
    manure: AmountOut
    napv_manure: CheckOut
    # Only for organic Farms (or when not stated).
    organic_manure: CheckOut | None
    field_applied: AmountOut
    wrg: CheckOut
    effective: AmountOut
    crops: list[CropCapOut]
    demand: FarmDemandOut
    # Organic Farms: mineral N fertilisers applied, with the rule that bans them.
    mineral_on_organic: list[MineralUseOut]
    mineral_citation: CitationOut | None
    missing: list[MissingOut]


class FertiliserReportOut(BaseModel):
    harvest_year: int
    header: ReportHeader
    lock: LockOut | None
    # The Farm Year Settings the report applied.
    settings: FarmYearSettingsOut
    # The predecessor classes a Plot can be given where Cropstar cannot derive one.
    predecessor_classes: list[PredecessorClassOut]
    rows: list[BalanceRowOut]
    whole_farm: WholeFarmOut
    # The sources of the rules this Harvest Year's report applies.
    sources: list[SourceOut]


@router.get("/harvest-years/{year}/fertiliser-report", operation_id="getFertiliserReport")
def read_fertiliser_report(year: Year, membership: FarmMembership, db: Db) -> FertiliserReportOut:
    """The fertiliser report (_Düngebericht_): the field balance of every Plot of the Harvest
    Year by NAPV Anlage 3, every figure with its inputs and legal source, or what is missing."""
    actor = _reader(membership)
    require_year(db, membership, year)
    rules = rules_for(year)
    balance = report_balance(db, membership.farm_id, year)
    settings = settings_for(db, membership.farm_id, year)
    names = {
        part.fertilisation.fertiliser.id: part.fertilisation.fertiliser.name
        for row in balance.rows
        for part in row.applied_parts
        if part.fertilisation.fertiliser
    }
    activity = db.get_one(Farm, membership.farm_id).land_use_activity
    return FertiliserReportOut(
        harvest_year=year,
        header=_header(db, membership, actor),
        lock=lock_out(db.get(HarvestYearLock, (membership.farm_id, year))),
        settings=settings_out(settings),
        predecessor_classes=[
            PredecessorClassOut(key=key, label=label, credit=float(credit))
            for key, label, credit in rules.predecessor_classes()
        ],
        rows=[balance_row(row, names, rules, activity) for row in balance.rows],
        whole_farm=_whole_farm(
            whole_farm.build(
                rules,
                balance,
                whole_farm.FarmSettings(
                    organic=settings.organic,
                    keeps_animals=settings.keeps_animals,
                    n_consuming_rotation=settings.n_consuming_rotation,
                ),
            ),
            names,
        ),
        sources=balance_sources(rules, balance.rows),
    )


def balance_sources(rules: RuleSet, rows: tuple[field_balance.Row, ...]) -> list[SourceOut]:
    return [
        SourceOut(
            id=s.id,
            short=s.short,
            citation=s.citation,
            url=s.url,
            retrieved_on=s.retrieved_on,
            note=s.note,
        )
        for s in _sources(rules, rows)
    ]


def _kg(value: Decimal | None) -> float | None:
    return None if value is None else float(value.quantize(Decimal("0.01")))


def _citation(citation: Citation | None) -> CitationOut | None:
    if citation is None:
        return None
    return CitationOut(source_id=citation.source.id, ref=citation.ref, note=citation.note)


def _sources(rules: RuleSet, rows: tuple[field_balance.Row, ...]) -> list[Source]:
    """The sources of the year's rules, and those cited by deviations (e.g. AMA guidance)."""
    found = {s.id: s for s in rules.sources()}
    for row in rows:
        for deviation in row.deviations:
            found.setdefault(deviation.citation.source.id, deviation.citation.source)
    return list(found.values())


def _citation_out(citation: Citation) -> CitationOut:
    return CitationOut(source_id=citation.source.id, ref=citation.ref, note=citation.note)


def _predecessor(p: field_balance.Predecessor) -> PredecessorOut:
    return PredecessorOut(
        plot_id=p.plot_id,
        harvest_year=p.harvest_year,
        field_number=p.field_number,
        plot_number=p.plot_number,
        land_use_name=p.land_use_name,
        share=float(p.share),
    )


def _figure(figure: field_balance.Figure) -> FigureOut:
    return FigureOut(
        value=_kg(figure.value),
        citation=_citation(figure.citation),
        rule=figure.rule,
        missing=list(dict.fromkeys(item.what for item in figure.missing)),
    )


def _variants(rules: RuleSet, land_use_code: str) -> tuple[str, ...]:
    land_use = rules.land_use(land_use_code)
    if isinstance(land_use, Value) and land_use.value.variant is not None:
        return VARIANT_CROPS[land_use.value.variant]
    return ()


def balance_row(
    row: field_balance.Row,
    names: dict[uuid.UUID, str],
    rules: RuleSet,
    activity: dict[str, bool],
) -> BalanceRowOut:
    plot = row.plot
    detail = row.removal_detail
    return BalanceRowOut(
        plot=BalancePlotOut(
            id=plot.id,
            field_id=plot.field_id,
            field_number=plot.field_number,
            field_name=plot.field_name,
            number=plot.number,
            land_use_code=plot.land_use_code,
            land_use_name=plot.land_use_name,
            land_use_category=land_use_category(plot.land_use_code),
            declared_area_ha=float(plot.area_ha),
            active=is_active(plot.land_use_code, activity),
            kg_number=plot.kg_number,
            ackerzahl=plot.ackerzahl,
        ),
        excluded=row.excluded,
        crop=CropOut(key=row.crop.key, label=row.crop.label, basis=row.crop_basis)
        if row.crop
        else None,
        land_use_citation=_citation(row.land_use_citation),
        area_type=row.area_type,
        area_citation=_citation(row.area_citation),
        yield_t_per_ha=_kg(row.yield_t_per_ha),
        moisture_percent=_kg(row.moisture_percent),
        crude_protein_percent=_kg(row.crude_protein_percent),
        harvests=[
            HarvestOut(
                operation_id=h.operation_id,
                task_id=h.task_id,
                performed_on=h.performed_on,
                product=HarvestedProduct(h.product) if h.product else None,
                note=h.note,
                yield_t_per_ha=_kg(h.yield_t_per_ha),
                moisture_percent=_kg(h.moisture_percent),
                crude_protein_percent=_kg(h.crude_protein_percent),
            )
            for h in row.harvests
        ],
        yield_level=row.yield_level,
        yield_level_citation=_citation(row.yield_level_citation),
        yield_level_basis=row.yield_level_basis,
        yield_level_unverified=row.yield_level_unverified,
        details=PlotFertilisationOut(
            plot_id=plot.id,
            yield_level=plot.chosen_level,
            yield_level_reason=plot.chosen_level_reason,
            crop_variant=plot.crop_variant,
            predecessor_class=plot.predecessor_class,
            legume_cap_condition=plot.legume_cap_condition,
            cap_kg_n_per_ha=plot.entered_cap,
            cap_source=plot.cap_source,
            fertilisation_note=plot.note,
            starting_carry=plot.starting_carry,
            cover_crop_credit=plot.cover_crop_credit,
            expected_yield_t_per_ha=plot.expected_yield,
        ),
        has_yield_levels=row.crop is not None and rules.has_yield_levels(row.crop),
        variant_options=[
            CropOut(key=key, label=rules.crop(key).label, basis=None)
            for key in _variants(rules, plot.land_use_code)
        ],
        legume_condition_applies=row.crop is not None
        and row.crop.key in ("sojabohne", "koernererbse", "ackerbohne"),
        cap=_figure(row.cap),
        credit=_figure(row.credit),
        credit_parts=[
            CreditPartOut(
                predecessor=_predecessor(p.predecessor) if p.predecessor else None,
                basis=p.basis,
                label=p.label,
                credit=_kg(p.credit),
                citation=_citation(p.citation),
                dry_matter_t_per_ha=_kg(p.dry_matter_t_per_ha),
            )
            for p in row.credit_parts
        ],
        carry=_figure(row.carry),
        carry_basis=row.carry_basis,
        carry_parts=[
            CarryPartOut(
                predecessor=_predecessor(p.predecessor),
                balance=_kg(p.balance),
                carried=_kg(p.carried),
            )
            for p in row.carry_parts
        ],
        carry_factor=float(row.carry_factor) if row.carry_factor is not None else None,
        carry_threshold=_kg(row.carry_rule.carry_threshold) if row.carry_rule else None,
        carry_cap=_kg(row.carry_rule.carry_cap) if row.carry_rule else None,
        allowed=_figure(row.allowed),
        applied=_figure(row.applied),
        applied_parts=[_applied_part(p) for p in row.applied_parts],
        removal=_figure(row.removal),
        removal_detail=RemovalDetailOut(
            basis=detail.basis,
            factor_kg_n_per_t=_kg(detail.factor_kg_n_per_t),
            cell=MatrixCellOut(
                crude_protein_percent=float(detail.cell.crude_protein),
                moisture_percent=float(detail.cell.moisture),
            )
            if detail.cell
            else None,
        ),
        balance_per_ha=_figure(row.balance_per_ha),
        balance_per_plot=_figure(row.balance_per_plot),
        exceeded_by=_kg(row.exceeded_by),
        notices=[
            NoticeOut(
                kind=n.kind,
                threshold=float(n.threshold),
                citation=_citation_out(n.citation),
                carried=_kg(n.carried),
            )
            for n in row.notices
        ],
        deviations=[
            DeviationOut(kind=d.kind, citation=_citation_out(d.citation)) for d in row.deviations
        ],
        missing=[_missing(m, names) for m in row.missing],
    )


def _missing(m: field_balance.MissingItem, names: dict[uuid.UUID, str]) -> MissingOut:
    return MissingOut(
        what=m.what,
        operation_id=m.operation_id,
        task_id=m.task_id,
        farm_input_id=m.farm_input_id,
        farm_input_name=names.get(m.farm_input_id) if m.farm_input_id else None,
        plot_id=m.plot_id,
    )


def _whats(items: tuple[field_balance.MissingItem, ...]) -> list[field_balance.Missing]:
    return list(dict.fromkeys(item.what for item in items))


def _amount(amount: whole_farm.Amount) -> AmountOut:
    return AmountOut(kg=_kg(amount.kg), missing=_whats(amount.missing))


def _check(check: whole_farm.Check) -> CheckOut:
    return CheckOut(
        limit=check.limit,
        kg=_kg(check.kg),
        per_ha=_kg(check.per_ha),
        limit_kg_n_per_ha=_kg(check.limit_kg_n_per_ha),
        result=check.result,
        exceeded_by=_kg(check.exceeded_by),
        citation=_citation(check.citation),
        missing=_whats(check.missing),
    )


def _whole_farm(report: whole_farm.WholeFarm, names: dict[uuid.UUID, str]) -> WholeFarmOut:
    def kg(value: Decimal) -> float:
        return float(value.quantize(Decimal("0.01")))

    demand = report.demand
    return WholeFarmOut(
        area_ha=float(report.area_ha),
        fertilised_area_ha=float(report.fertilised_area_ha),
        lines=[
            CategoryLineOut(
                category=line.category,
                manure=line.manure,
                by_origin=[
                    OriginAmountOut(origin=origin, kg=kg(value))
                    for origin, value in line.by_origin.items()
                ],
                ab_lager=kg(line.ab_lager),
                application_loss=_float(line.application_loss),
                field_applied=kg(line.field_applied),
                annual_availability=_float(line.annual_availability),
                effective=kg(line.effective),
                citation=_citation(line.citation),
            )
            for line in report.lines
        ],
        animal_n=_amount(report.animal_n),
        taken_over=_amount(report.taken_over),
        manure=_amount(report.manure),
        napv_manure=_check(report.napv_manure),
        organic_manure=_check(report.organic_manure) if report.organic_manure else None,
        field_applied=_amount(report.field_applied),
        wrg=_check(report.wrg),
        effective=_amount(report.effective),
        crops=[
            CropCapOut(
                crop_key=crop.crop_key,
                label=crop.label,
                yield_level=crop.yield_level,
                area_ha=float(crop.area_ha),
                plots=crop.plots,
                cap=_kg(crop.cap),
                carry=_kg(crop.carry),
                credit=_kg(crop.credit),
                allowed_kg=_kg(crop.allowed_kg),
                missing=_whats(crop.missing),
            )
            for crop in report.crops
        ],
        demand=FarmDemandOut(
            caps_kg=_kg(demand.caps_kg),
            carry_kg=_kg(demand.carry_kg),
            credit_kg=_kg(demand.credit_kg),
            demand_kg=_kg(demand.demand_kg),
            effective_kg=_kg(demand.effective_kg),
            balance_kg=_kg(demand.balance_kg),
            result=demand.result,
            missing=_whats(demand.missing),
        ),
        mineral_on_organic=[
            MineralUseOut(
                plot_id=use.plot.id,
                field_number=use.plot.field_number,
                plot_number=use.plot.number,
                land_use_name=use.plot.land_use_name,
                operation_id=use.part.fertilisation.operation_id,
                task_id=use.part.fertilisation.task_id,
                performed_on=use.part.fertilisation.performed_on,
                farm_input=LogFarmInput(
                    id=use.part.fertilisation.fertiliser.id,
                    name=use.part.fertilisation.fertiliser.name,
                )
                if use.part.fertilisation.fertiliser
                else None,
                kg=kg(use.kg),
            )
            for use in report.mineral_on_organic
        ],
        mineral_citation=_citation(report.mineral_citation),
        missing=[_missing(m, names) for m in report.missing],
    )


def _float(value: Decimal | None) -> float | None:
    return None if value is None else float(value)


def _applied_part(part: field_balance.AppliedPart) -> AppliedPartOut:
    f = part.fertilisation
    fertiliser = f.fertiliser
    return AppliedPartOut(
        operation_id=f.operation_id,
        task_id=f.task_id,
        performed_on=f.performed_on,
        farm_input=LogFarmInput(id=fertiliser.id, name=fertiliser.name) if fertiliser else None,
        category=fertiliser.category if fertiliser else None,
        amount=_kg(f.amount),
        unit=f.unit,
        basis=part.basis,
        total_n=_kg(part.total_n),
        application_loss=float(part.factors.application_loss) if part.factors else None,
        annual_availability=float(part.factors.annual_availability) if part.factors else None,
        effective_n=_kg(part.effective_n),
        citation=_citation(part.citation),
    )
