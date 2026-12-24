"""The field balance (_Schlagbilanz_) of one Harvest Year: per Plot the cap, the predecessor
credit, the applied annually effective N, the removal by harvest and the balance.

It follows NAPV Anlage 3: the cap of the crop and achieved yield level (Abschn. I, Table 2 for
Fields in Anlage-5 areas) less the predecessor credit (Abschn. III) is what may be applied; the
balance is predecessor credit plus applied N minus removal (Abschn. V Tab. 3). Crops without a
removal factor are balanced against the cap of their achieved yield level (Abschn. V).

Every figure carries its inputs and citation, or what is missing. Nothing missing is ever
counted as 0, and a figure built on a missing one is missing too. Cropstar's own readings of
the law are named: a perennial crop that stays (same Land Use as its predecessor) gets no
predecessor credit, because the credit applies after breaking up the stand; forage without a
recorded yield (the NAPV does not require one, § 9 Abs. 6 Z 5) is balanced against its cap.

Pure: Plots with their Done Operations in, rows out. Which Operations count is the caller's
choice.
"""

import enum
import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from cropstar_api import nutrients
from cropstar_api.fertilisation_rules import (
    VARIANT_CROPS,
    WHEAT_QUALITY_PROTEIN,
    AreaType,
    Citation,
    Crop,
    CropKind,
    Factors,
    Gap,
    LandUseRule,
    LandUseStatus,
    MatrixCell,
    Oepul16,
    Removal,
    Rule,
    RuleSet,
    Source,
    Unknown,
    Value,
    Variant,
    YieldLevel,
)
from cropstar_api.models import FarmInputUnit, FertiliserCategory, FertiliserOrigin, ValueSource
from cropstar_api.operation_details import FertilisationUnit


class Missing(enum.StrEnum):
    """What keeps a figure from being assessed."""

    RULES = "rules"
    LAND_USE = "land_use"
    CROP_NOT_LISTED = "crop_not_listed"
    CROP_VARIANT = "crop_variant"
    CRUDE_PROTEIN = "crude_protein"
    MOISTURE = "moisture"
    YIELD = "yield"
    KG_NUMBER = "kg_number"
    PREDECESSOR = "predecessor"
    PREDECESSOR_LAND_USE = "predecessor_land_use"
    PREDECESSOR_DETAILS = "predecessor_details"
    COVER_CROP = "cover_crop"
    FERTILISER = "fertiliser"
    AMOUNT = "amount"
    FERTILISER_CATEGORY = "fertiliser_category"
    FERTILISER_CONTENTS = "fertiliser_contents"
    UNIT_MISMATCH = "unit_mismatch"
    AVAILABLE_N = "available_n"
    # The Farm Year Settings do not say whether the Farm irrigates.
    IRRIGATION_UNSTATED = "irrigation_unstated"
    # Irrigation N (NAPV Anlage 3 Abschn. IV) is not supported yet.
    IRRIGATION = "irrigation"
    # ÖPUL 16: the carry-over from the year before cannot be computed; a starting value is needed.
    CARRY_START = "carry_start"
    # ÖPUL 16: an earlier Plot's balance is not assessable.
    PREVIOUS_BALANCE = "previous_balance"
    # ÖPUL 16: the Farm Year Settings of the year before do not state the factor (0.8 / 0.6).
    OEPUL16_FACTOR = "oepul16_factor"
    # Whole farm: a manure without origin (own animals, contract, bought).
    FERTILISER_ORIGIN = "fertiliser_origin"
    # Whole farm: the Farm Year Settings do not say whether the Farm keeps animals, is organic
    # or has an N-consuming rotation.
    ANIMALS_UNSTATED = "animals_unstated"
    ORGANIC_UNSTATED = "organic_unstated"
    ROTATION_UNSTATED = "rotation_unstated"
    # Whole farm: N from the Farm's own animals (NAPV Anlage 4) is not supported yet.
    ANIMAL_N = "animal_n"


@dataclass(frozen=True)
class MissingItem:
    what: Missing
    # Where to fix it, if it is one Operation, Farm Input or earlier Plot.
    operation_id: uuid.UUID | None = None
    task_id: uuid.UUID | None = None
    farm_input_id: uuid.UUID | None = None
    plot_id: uuid.UUID | None = None


class CropBasis(enum.StrEnum):
    LAND_USE = "land_use"
    # Weizen < / ≥ 14 % RP from the crude protein of the harvest.
    CRUDE_PROTEIN = "crude_protein"
    # Chosen on the Plot (wheat quality, feed or malting barley).
    CHOSEN = "chosen"
    # Not in the NAPV: balanced against the cap entered on the Plot with its source.
    ENTERED_CAP = "entered_cap"


class LevelBasis(enum.StrEnum):
    # The yield band the actual yield falls in.
    YIELD = "yield"
    # Chosen on the Plot, with a reason.
    CHOSEN = "chosen"
    # The yield gives "high", but an Ackerzahl below 30 allows at most "mittel".
    ACKERZAHL = "ackerzahl"


class CoverCropCredit(enum.StrEnum):
    """What a cover crop before the main crop adds (NAPV Anlage 3 Abschn. III Tab. 1)."""

    # Up to 60 % legumes: nothing.
    NONE = "none"
    # More than 60 % legumes, harvested or fed: 10 kg N/ha.
    USED_OVER_60 = "used_over_60"
    # More than 60 % legumes, mulched or worked in: 20 kg N/ha.
    UNUSED_OVER_60 = "unused_over_60"


_COVER_CROP_CLASSES = {
    CoverCropCredit.USED_OVER_60: "zf_genutzt_leg_ueber_60",
    CoverCropCredit.UNUSED_OVER_60: "zf_ungenutzt_leg_ueber_60",
}


class CreditBasis(enum.StrEnum):
    TABLE = "table"
    # Luzerne: the class follows from the dry matter harvested from it.
    DRY_MATTER = "dry_matter"
    # The perennial crop stays; no breaking up, no credit (Cropstar's reading).
    SAME_PERENNIAL = "same_perennial"
    # Chosen on the Plot where Cropstar cannot derive it.
    CHOSEN = "chosen"
    # A cover crop with more than 60 % legumes, added to the predecessors' credit.
    COVER_CROP = "cover_crop"


class AppliedBasis(enum.StrEnum):
    # Total N times (1 - loss) times the category's availability, NAPV § 1 Abs. 2 Z 14.
    LEGAL_FACTORS = "legal_factors"
    # No legal factor for the category: the Farm Input's own available N.
    FARM_INPUT = "farm_input"


class CarryBasis(enum.StrEnum):
    # The Farm does not take part in ÖPUL 16 this year.
    NOT_PARTICIPATING = "not_participating"
    # The Field lies outside the area of ÖPUL 16 (SRL Anhang G).
    OUTSIDE_AREA = "outside_area"
    # The year before was not under ÖPUL 16.
    PREVIOUS_NOT_PARTICIPATING = "previous_not_participating"
    # From the Predecessors' balances of the year before.
    COMPUTED = "computed"
    # Entered on the Plot.
    STARTING = "starting"


class NoticeKind(enum.StrEnum):
    # ÖPUL 16: the balance is above the threshold; the excess is carried to the next crop.
    CARRY_OVER = "carry_over"
    # ÖPUL 16: the balance is above 30 kg N/ha; the next crop or a catch crop by 15 November.
    AUTUMN_SOWING = "autumn_sowing"


class DeviationKind(enum.StrEnum):
    # ÖPUL 16: grain legumes and forage are balanced with their N demand, not yield times factor;
    # farmdok uses 55 kg N/t for soy in every case.
    OEPUL16_DEMAND = "oepul16_demand"


class RemovalBasis(enum.StrEnum):
    FACTOR = "factor"
    MATRIX = "matrix"
    # Crops not in Abschn. V: the cap of the achieved yield level.
    CAP = "cap"
    # Forage without a recorded yield: its cap (Cropstar's reading).
    FORAGE_CAP = "forage_cap"
    # ÖPUL 16: grain legumes and forage with their N demand (the cap) instead of their removal.
    OEPUL16_DEMAND = "oepul16_demand"


# ── Input ───────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Harvest:
    operation_id: uuid.UUID
    task_id: uuid.UUID
    performed_on: date | None
    product: str | None
    yield_t_per_ha: Decimal | None
    moisture_percent: Decimal | None = None
    crude_protein_percent: Decimal | None = None
    # Not used by the balance; kept so the harvest can be edited without losing it.
    note: str | None = None


@dataclass(frozen=True)
class Fertiliser:
    id: uuid.UUID
    name: str
    category: FertiliserCategory | None
    unit: FarmInputUnit | None
    total_n: Decimal | None
    available_n: Decimal | None
    value_source: ValueSource | None
    origin: FertiliserOrigin | None = None


@dataclass(frozen=True)
class Fertilisation:
    operation_id: uuid.UUID
    task_id: uuid.UUID
    performed_on: date | None
    fertiliser: Fertiliser | None
    amount: Decimal | None
    unit: FertilisationUnit | None


@dataclass(frozen=True)
class Predecessor:
    plot_id: uuid.UUID
    harvest_year: int
    field_number: int
    plot_number: int
    land_use_code: str
    land_use_name: str
    # Share of the Plot this Predecessor covers, 0 to 1.
    share: Decimal
    harvests: tuple[Harvest, ...] = ()


@dataclass(frozen=True)
class PlotIn:
    id: uuid.UUID
    field_id: uuid.UUID
    field_number: int
    number: int
    land_use_code: str
    land_use_name: str
    area_ha: Decimal
    kg_number: int | None
    predecessors: tuple[Predecessor, ...] = ()
    harvests: tuple[Harvest, ...] = ()
    fertilisations: tuple[Fertilisation, ...] = ()
    # Done sowings of a cover crop on the Plot.
    cover_crops: tuple[uuid.UUID, ...] = ()
    field_name: str | None = None
    ackerzahl: int | None = None
    # What the Farm stated on the Plot where the report cannot derive it.
    chosen_level: YieldLevel | None = None
    chosen_level_reason: str | None = None
    crop_variant: str | None = None
    predecessor_class: str | None = None
    legume_cap_condition: bool = False
    entered_cap: Decimal | None = None
    cap_source: str | None = None
    note: str | None = None
    starting_carry: Decimal | None = None
    cover_crop_credit: CoverCropCredit | None = None
    # Not used by the balance itself; the Planning page assumes it before the harvest.
    expected_yield: Decimal | None = None


@dataclass(frozen=True)
class Settings:
    """The Farm Year Settings the balance depends on; None means not stated."""

    irrigates: bool | None = False
    # Takes part in ÖPUL measure 16, with the share of the balance carried (0.8 or 0.6).
    oepul16: bool = False
    oepul16_factor: Decimal | None = None


# ── Output ──────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Figure:
    """kg N per ha (or per Plot), or None with what is missing."""

    value: Decimal | None
    citation: Citation | None = None
    rule: Rule | None = None
    missing: tuple[MissingItem, ...] = ()


@dataclass(frozen=True)
class CreditPart:
    # None when the credit was chosen on the Plot.
    predecessor: Predecessor | None
    basis: CreditBasis
    label: str | None
    credit: Decimal | None
    citation: Citation | None
    dry_matter_t_per_ha: Decimal | None = None


@dataclass(frozen=True)
class AppliedPart:
    fertilisation: Fertilisation
    basis: AppliedBasis | None
    total_n: Decimal | None
    factors: Factors | None
    effective_n: Decimal | None
    citation: Citation | None


@dataclass(frozen=True)
class CarryPart:
    predecessor: Predecessor
    # The Predecessor's balance (kg N/ha) and what of it is carried.
    balance: Decimal | None
    carried: Decimal | None


@dataclass(frozen=True)
class Notice:
    kind: NoticeKind
    threshold: Decimal
    citation: Citation
    # For a carry-over: kg N/ha the next crop gets (after cap and factor), when known.
    carried: Decimal | None = None


@dataclass(frozen=True)
class Deviation:
    kind: DeviationKind
    citation: Citation


@dataclass(frozen=True)
class RemovalDetail:
    basis: RemovalBasis | None
    factor_kg_n_per_t: Decimal | None = None
    cell: MatrixCell | None = None


@dataclass(frozen=True)
class Row:
    plot: PlotIn
    excluded: bool
    crop: Crop | None
    crop_basis: CropBasis | None
    land_use_citation: Citation | None
    area_type: AreaType | None
    area_citation: Citation | None
    yield_t_per_ha: Decimal | None
    moisture_percent: Decimal | None
    crude_protein_percent: Decimal | None
    harvests: tuple[Harvest, ...]
    yield_level: YieldLevel | None
    yield_level_citation: Citation | None
    yield_level_basis: LevelBasis | None
    # "High" without a known Ackerzahl: allowed only from Ackerzahl 30, not checked.
    yield_level_unverified: bool
    cap: Figure
    credit: Figure
    credit_parts: tuple[CreditPart, ...]
    # ÖPUL 16: N carried over from the year before; 0 where it does not apply.
    carry: Figure
    carry_basis: CarryBasis | None
    carry_parts: tuple[CarryPart, ...]
    carry_factor: Decimal | None
    # Threshold and cap of the year whose balance is carried.
    carry_rule: Oepul16 | None
    allowed: Figure
    applied: Figure
    applied_parts: tuple[AppliedPart, ...]
    removal: Figure
    removal_detail: RemovalDetail
    balance_per_ha: Figure
    balance_per_plot: Figure
    # How far applied N goes beyond what was allowed; None when within or not assessable.
    exceeded_by: Decimal | None
    notices: tuple[Notice, ...]
    deviations: tuple[Deviation, ...]
    missing: tuple[MissingItem, ...]


@dataclass(frozen=True)
class FieldBalance:
    harvest_year: int
    rows: tuple[Row, ...]


@dataclass(frozen=True)
class PreviousYear:
    """The balance of the Harvest Year before, for the ÖPUL 16 carry-over."""

    rules: RuleSet
    settings: Settings
    rows: Mapping[uuid.UUID, Row]


def build(
    rules: RuleSet,
    plots: Iterable[PlotIn],
    settings: Settings | None = None,
    previous: PreviousYear | None = None,
) -> FieldBalance:
    stated = settings or Settings()
    rows = sorted(
        (_row(rules, plot, stated, previous) for plot in plots),
        key=lambda r: (r.plot.field_number, r.plot.number),
    )
    return FieldBalance(rules.harvest_year, tuple(rows))


# ── One Plot ────────────────────────────────────────────────────────────────


@dataclass
class _Context:
    rules: RuleSet
    plot: PlotIn
    missing: list[MissingItem] = field(default_factory=list)

    def gap(self, what: Missing, **refs: uuid.UUID | None) -> tuple[MissingItem, ...]:
        item = MissingItem(what, **refs)
        if item not in self.missing:
            self.missing.append(item)
        return (item,)


def _row(rules: RuleSet, plot: PlotIn, settings: Settings, previous: PreviousYear | None) -> Row:
    ctx = _Context(rules, plot)
    land_use = rules.land_use(plot.land_use_code)
    if isinstance(land_use, Value) and land_use.value.status is LandUseStatus.EXCLUDED:
        return _excluded(ctx, land_use.citation)

    crop, crop_basis, crop_gap = _crop(ctx, land_use)
    area_type, area_citation, area_gap = _area_type(ctx)
    main = _main_harvests(ctx, crop)
    yield_t = sum((h.yield_t_per_ha for h in main if h.yield_t_per_ha is not None), Decimal(0))
    yields_known = bool(main) and all(h.yield_t_per_ha is not None for h in main)
    moisture = _weighted(main, "moisture_percent")
    protein = _weighted(main, "crude_protein_percent")

    level: Value[YieldLevel] | Unknown | None = None
    level_basis: LevelBasis | None = None
    level_gap: tuple[MissingItem, ...] = ()
    if crop is not None and rules.has_yield_levels(crop):
        level, level_basis, level_gap = _yield_level(ctx, crop, main, yields_known, yield_t)
    unverified = isinstance(level, Value) and level.value in _HIGH and plot.ackerzahl is None

    cap = _cap(ctx, crop, crop_basis, crop_gap, area_type, area_gap, level, level_gap)
    credit, credit_parts = _credit(ctx, crop)
    carry, carry_basis, carry_parts, factor = _carry(ctx, settings, previous)
    carry_rule = previous.rules.oepul16() if previous is not None and factor is not None else None
    irrigation = _irrigation(ctx, settings)
    allowed = _difference(cap, _plus(credit, carry), irrigation)
    applied, applied_parts = _applied(ctx)
    deviations: tuple[Deviation, ...] = ()
    if settings.oepul16 and crop is not None and _by_demand(crop):
        removal, detail = _demand(cap)
        deviations = (Deviation(DeviationKind.OEPUL16_DEMAND, _gwa(rules)),)
    else:
        removal, detail = _removal(
            ctx, crop, crop_gap, main, yields_known, yield_t, moisture, protein, level, cap
        )
    balance = _sum(_plus(credit, carry), applied, removal, irrigation)
    per_plot = (
        Figure(balance.value * plot.area_ha)
        if balance.value is not None
        else Figure(None, missing=balance.missing)
    )
    exceeded = (
        applied.value - allowed.value
        if applied.value is not None and allowed.value is not None and applied.value > allowed.value
        else None
    )
    return Row(
        plot=plot,
        excluded=False,
        crop=crop,
        crop_basis=crop_basis,
        land_use_citation=land_use.citation if isinstance(land_use, Value) else None,
        area_type=area_type,
        area_citation=area_citation,
        yield_t_per_ha=yield_t if yields_known else None,
        moisture_percent=moisture,
        crude_protein_percent=protein,
        harvests=tuple(main),
        yield_level=level.value if isinstance(level, Value) else None,
        yield_level_citation=level.citation if isinstance(level, Value) else None,
        yield_level_basis=level_basis,
        yield_level_unverified=unverified,
        cap=cap,
        credit=credit,
        credit_parts=credit_parts,
        allowed=allowed,
        applied=applied,
        applied_parts=applied_parts,
        removal=removal,
        removal_detail=detail,
        balance_per_ha=balance,
        balance_per_plot=per_plot,
        exceeded_by=exceeded,
        notices=_notices(rules, settings, balance),
        deviations=deviations,
        missing=tuple(ctx.missing),
        carry=carry,
        carry_basis=carry_basis,
        carry_parts=carry_parts,
        carry_factor=factor,
        carry_rule=carry_rule.value if isinstance(carry_rule, Value) else None,
    )


def _excluded(ctx: _Context, citation: Citation) -> Row:
    """Not balanced, but what was applied on it is kept: it counts for the whole farm."""
    none = Figure(None)
    applied, applied_parts = _applied(ctx) if ctx.plot.fertilisations else (none, ())
    return Row(
        plot=ctx.plot,
        excluded=True,
        crop=None,
        crop_basis=None,
        land_use_citation=citation,
        area_type=None,
        area_citation=None,
        yield_t_per_ha=None,
        moisture_percent=None,
        crude_protein_percent=None,
        harvests=(),
        yield_level=None,
        yield_level_citation=None,
        yield_level_basis=None,
        yield_level_unverified=False,
        cap=none,
        credit=none,
        credit_parts=(),
        allowed=none,
        applied=applied,
        applied_parts=applied_parts,
        removal=none,
        removal_detail=RemovalDetail(None),
        balance_per_ha=none,
        balance_per_plot=none,
        exceeded_by=None,
        notices=(),
        deviations=(),
        missing=tuple(ctx.missing),
        carry=none,
        carry_basis=None,
        carry_parts=(),
        carry_factor=None,
        carry_rule=None,
    )


def _crop(
    ctx: _Context, land_use: Value[LandUseRule] | Unknown
) -> tuple[Crop | None, CropBasis | None, tuple[MissingItem, ...]]:
    if isinstance(land_use, Unknown):
        what = Missing.RULES if land_use.gap is Gap.OUTSIDE_VALIDITY else Missing.LAND_USE
        return None, None, ctx.gap(what)
    rule = land_use.value
    plot = ctx.plot
    if rule.status is LandUseStatus.NOT_LISTED:
        # A cap counts only with its source; until then it is stated but not used.
        if plot.entered_cap is None or not plot.cap_source:
            return None, None, ctx.gap(Missing.CROP_NOT_LISTED)
        # Listed in Abschn. V only (Mohn, Kümmel): the entered cap, the legal removal factor.
        if rule.crop is not None:
            return rule.crop, CropBasis.ENTERED_CAP, ()
        entered = Crop(
            plot.land_use_code, plot.land_use_name, Removal.CAP, "grain", CropKind.ARABLE
        )
        return entered, CropBasis.ENTERED_CAP, ()
    if rule.status is LandUseStatus.CROP:
        return rule.crop, CropBasis.LAND_USE, ()
    if rule.variant is not None and plot.crop_variant in VARIANT_CROPS[rule.variant]:
        return ctx.rules.crop(plot.crop_variant), CropBasis.CHOSEN, ()
    if rule.variant is Variant.WHEAT_QUALITY:
        grain = [h for h in ctx.plot.harvests if h.product in ("grain", None)]
        protein = _weighted(grain, "crude_protein_percent")
        if protein is None:
            return None, None, ctx.gap(Missing.CRUDE_PROTEIN, **_first_op(grain))
        low, high = VARIANT_CROPS[Variant.WHEAT_QUALITY]
        key = high if protein >= WHEAT_QUALITY_PROTEIN else low
        return ctx.rules.crop(key), CropBasis.CRUDE_PROTEIN, ()
    return None, None, ctx.gap(Missing.CROP_VARIANT)


def _area_type(ctx: _Context) -> tuple[AreaType | None, Citation | None, tuple[MissingItem, ...]]:
    if ctx.plot.kg_number is None:
        return None, None, ctx.gap(Missing.KG_NUMBER)
    found = ctx.rules.area_type(ctx.plot.kg_number)
    if isinstance(found, Unknown):
        return None, None, ctx.gap(Missing.RULES)
    return found.value, found.citation, ()


def _main_harvests(ctx: _Context, crop: Crop | None) -> list[Harvest]:
    """Harvests of the crop's main product; one recorded without product counts as it."""
    product = crop.main_product if crop else "grain"
    return [h for h in ctx.plot.harvests if h.product in (product, None)]


def _yield_gap(ctx: _Context, main: list[Harvest]) -> tuple[MissingItem, ...]:
    without = [h for h in main if h.yield_t_per_ha is None]
    if without:
        return tuple(
            item
            for h in without
            for item in ctx.gap(Missing.YIELD, operation_id=h.operation_id, task_id=h.task_id)
        )
    return ctx.gap(Missing.YIELD)


def _yield_level(
    ctx: _Context, crop: Crop, main: list[Harvest], yields_known: bool, yield_t: Decimal
) -> tuple[Value[YieldLevel] | Unknown | None, LevelBasis | None, tuple[MissingItem, ...]]:
    """The chosen level, else the yield's band; "high" only from Ackerzahl 30 (Anlage 3
    Abschn. I)."""
    plot = ctx.plot
    # A chosen level counts only with its reason.
    if plot.chosen_level is not None and plot.chosen_level_reason:
        bands = ctx.rules.yield_level(crop, Decimal(0))
        citation = bands.citation if isinstance(bands, Value) else None
        if citation is None:
            return Unknown(Gap.OUTSIDE_VALIDITY), None, ctx.gap(Missing.RULES)
        return Value(plot.chosen_level, citation), LevelBasis.CHOSEN, ()
    if not yields_known:
        return None, None, _yield_gap(ctx, main)
    level = ctx.rules.yield_level(crop, yield_t)
    if (
        isinstance(level, Value)
        and level.value in _HIGH
        and plot.ackerzahl is not None
        and plot.ackerzahl < 30
    ):
        return Value(YieldLevel.MEDIUM, level.citation), LevelBasis.ACKERZAHL, ()
    return level, LevelBasis.YIELD if isinstance(level, Value) else None, ()


def _cap(
    ctx: _Context,
    crop: Crop | None,
    crop_basis: CropBasis | None,
    crop_gap: tuple[MissingItem, ...],
    area_type: AreaType | None,
    area_gap: tuple[MissingItem, ...],
    level: Value[YieldLevel] | Unknown | None,
    level_gap: tuple[MissingItem, ...],
) -> Figure:
    if isinstance(level, Unknown):
        level_gap += ctx.gap(Missing.RULES)
    gaps = crop_gap + area_gap + level_gap
    if crop is None or area_type is None or gaps:
        return Figure(None, missing=gaps)
    if crop_basis is CropBasis.ENTERED_CAP and ctx.plot.entered_cap is not None:
        return Figure(ctx.plot.entered_cap, _entered(ctx.plot.cap_source))
    level_value = level.value if isinstance(level, Value) else None
    found = ctx.rules.cap(crop, area_type, level_value)
    if ctx.plot.legume_cap_condition:
        conditional = ctx.rules.cap(crop, area_type, conditional=True)
        found = conditional if isinstance(conditional, Value) else found
    if isinstance(found, Unknown):
        return Figure(None, missing=ctx.gap(Missing.RULES))
    return Figure(found.value, found.citation)


def _credit(ctx: _Context, crop: Crop | None) -> tuple[Figure, tuple[CreditPart, ...]]:
    plot = ctx.plot
    if plot.predecessor_class is not None:
        chosen = ctx.rules.predecessor_credit(plot.predecessor_class)
        if isinstance(chosen, Unknown):
            return Figure(None, missing=ctx.gap(Missing.RULES)), ()
        label, value = chosen.value
        part = CreditPart(None, CreditBasis.CHOSEN, label, value, chosen.citation)
        return Figure(value, chosen.citation), (part,)
    if not plot.predecessors:
        return Figure(None, missing=ctx.gap(Missing.PREDECESSOR)), ()
    perennial = crop is not None and crop.kind in (CropKind.FORAGE, CropKind.FALLOW)
    parts: list[CreditPart] = []
    gaps: list[MissingItem] = []
    for predecessor in plot.predecessors:
        if perennial and predecessor.land_use_code == plot.land_use_code:
            parts.append(
                CreditPart(predecessor, CreditBasis.SAME_PERENNIAL, None, Decimal(0), None)
            )
            continue
        part, gap = _credit_part(ctx, predecessor)
        parts.append(part)
        gaps += gap
    if plot.cover_crop_credit is None:
        for operation_id in plot.cover_crops:
            gaps += ctx.gap(Missing.COVER_CROP, operation_id=operation_id)
    cover = _cover_crop_part(ctx)
    if isinstance(cover, Unknown):
        gaps += ctx.gap(Missing.RULES)
    if gaps:
        return Figure(None, missing=tuple(gaps)), tuple(parts)
    shares = sum((p.predecessor.share for p in parts if p.predecessor), Decimal(0))
    if shares <= 0:
        return Figure(None, missing=ctx.gap(Missing.PREDECESSOR)), tuple(parts)
    credit = (
        sum((p.predecessor.share * (p.credit or 0) for p in parts if p.predecessor), Decimal(0))
        / shares
    )
    if isinstance(cover, CreditPart):
        # The cover crop adds to the main crop's residues (Cropstar's reading).
        credit += cover.credit or 0
        parts.append(cover)
    citation = next((p.citation for p in parts if p.citation), None)
    return Figure(credit, citation), tuple(parts)


def _cover_crop_part(ctx: _Context) -> CreditPart | Unknown | None:
    stated = ctx.plot.cover_crop_credit
    if stated is None or stated is CoverCropCredit.NONE:
        return None
    found = ctx.rules.predecessor_credit(_COVER_CROP_CLASSES[stated])
    if isinstance(found, Unknown):
        return found
    label, value = found.value
    return CreditPart(None, CreditBasis.COVER_CROP, label, value, found.citation)


def _credit_part(
    ctx: _Context, predecessor: Predecessor
) -> tuple[CreditPart, tuple[MissingItem, ...]]:
    land_use = ctx.rules.land_use(predecessor.land_use_code)
    unknown = CreditPart(predecessor, CreditBasis.TABLE, None, None, None)
    if isinstance(land_use, Unknown):
        return unknown, ctx.gap(Missing.PREDECESSOR_LAND_USE, plot_id=predecessor.plot_id)
    credit_class = land_use.value.predecessor
    basis = CreditBasis.TABLE
    dry_matter = None
    if credit_class == "luzerne_futter":
        dry_matter = _dry_matter(predecessor)
        if dry_matter is None:
            return unknown, ctx.gap(Missing.PREDECESSOR_DETAILS, plot_id=predecessor.plot_id)
        basis = CreditBasis.DRY_MATTER
        credit_class = "luzerne_futter_bis_6" if dry_matter < 6 else "luzerne_futter_ueber_6"
    elif credit_class in ("gruenbrache", "futterleguminosen"):
        return unknown, ctx.gap(Missing.PREDECESSOR_DETAILS, plot_id=predecessor.plot_id)
    found = ctx.rules.predecessor_credit(credit_class)
    if isinstance(found, Unknown):
        return unknown, ctx.gap(Missing.RULES)
    label, credit = found.value
    return CreditPart(predecessor, basis, label, credit, found.citation, dry_matter), ()


def _dry_matter(predecessor: Predecessor) -> Decimal | None:
    """t dry matter per ha harvested as forage; None unless every cut has yield and moisture.
    The table knows "< 6 t TM/ha" and "> 6 t TM/ha"; exactly 6 counts as the latter."""
    cuts = [h for h in predecessor.harvests if h.product == "forage"]
    if not cuts:
        return None
    total = Decimal(0)
    for cut in cuts:
        if cut.yield_t_per_ha is None or cut.moisture_percent is None:
            return None
        total += cut.yield_t_per_ha * (100 - cut.moisture_percent) / 100
    return total


def _applied(ctx: _Context) -> tuple[Figure, tuple[AppliedPart, ...]]:
    parts: list[AppliedPart] = []
    gaps: list[MissingItem] = []
    for fertilisation in ctx.plot.fertilisations:
        part, gap = _applied_part(ctx, fertilisation)
        parts.append(part)
        gaps += gap
    if gaps:
        return Figure(None, missing=tuple(gaps)), tuple(parts)
    total = sum((p.effective_n or Decimal(0) for p in parts), Decimal(0))
    citation = next((p.citation for p in parts if p.citation), None)
    return Figure(total, citation), tuple(parts)


def _applied_part(
    ctx: _Context, fertilisation: Fertilisation
) -> tuple[AppliedPart, tuple[MissingItem, ...]]:
    refs = {"operation_id": fertilisation.operation_id, "task_id": fertilisation.task_id}
    fertiliser = fertilisation.fertiliser
    empty = AppliedPart(fertilisation, None, None, None, None, None)
    if fertiliser is None:
        return empty, ctx.gap(Missing.FERTILISER, **refs)
    if fertilisation.amount is None or fertilisation.unit is None:
        return empty, ctx.gap(Missing.AMOUNT, **refs)
    if fertiliser.category is None:
        return empty, ctx.gap(Missing.FERTILISER_CATEGORY, farm_input_id=fertiliser.id)
    if fertiliser.unit is None:
        return empty, ctx.gap(Missing.FERTILISER_CONTENTS, farm_input_id=fertiliser.id)
    contents = nutrients.Contents(
        fertiliser.unit, fertiliser.total_n, fertiliser.available_n, None, None
    )
    per_ha = nutrients.applied(fertilisation.amount, fertilisation.unit, contents)
    if per_ha is None:
        return empty, ctx.gap(Missing.UNIT_MISMATCH, **refs)
    factors = ctx.rules.fertiliser_factors(fertiliser.category)
    if isinstance(factors, Value):
        if per_ha.total_n is None:
            return empty, ctx.gap(Missing.FERTILISER_CONTENTS, farm_input_id=fertiliser.id)
        f = factors.value
        effective = per_ha.total_n * (1 - f.application_loss) * f.annual_availability
        part = AppliedPart(
            fertilisation,
            AppliedBasis.LEGAL_FACTORS,
            per_ha.total_n,
            f,
            effective,
            factors.citation,
        )
        return part, ()
    if factors.gap is Gap.OUTSIDE_VALIDITY:
        return empty, ctx.gap(Missing.RULES)
    if per_ha.available_n is None:
        return empty, ctx.gap(Missing.AVAILABLE_N, farm_input_id=fertiliser.id)
    part = AppliedPart(
        fertilisation, AppliedBasis.FARM_INPUT, per_ha.total_n, None, per_ha.available_n, None
    )
    return part, ()


def _removal(
    ctx: _Context,
    crop: Crop | None,
    crop_gap: tuple[MissingItem, ...],
    main: list[Harvest],
    yields_known: bool,
    yield_t: Decimal,
    moisture: Decimal | None,
    protein: Decimal | None,
    level: Value[YieldLevel] | Unknown | None,
    cap: Figure,
) -> tuple[Figure, RemovalDetail]:
    if crop is None:
        return Figure(None, missing=crop_gap), RemovalDetail(None)
    if crop.removal is Removal.CAP:
        if cap.value is None:
            return Figure(None, missing=cap.missing), RemovalDetail(RemovalBasis.CAP)
        return Figure(cap.value, cap.citation), RemovalDetail(RemovalBasis.CAP)
    if crop.kind is CropKind.FORAGE and not main:
        if cap.value is None:
            return Figure(None, missing=cap.missing), RemovalDetail(RemovalBasis.FORAGE_CAP)
        return Figure(cap.value, cap.citation), RemovalDetail(RemovalBasis.FORAGE_CAP)
    if not yields_known:
        return Figure(None, missing=_yield_gap(ctx, main)), RemovalDetail(None)
    if crop.removal is Removal.FACTOR:
        level_value = level.value if isinstance(level, Value) else None
        factor = ctx.rules.removal_factor(crop, level_value, yield_t)
        if isinstance(factor, Unknown):
            return Figure(None, missing=ctx.gap(Missing.RULES)), RemovalDetail(RemovalBasis.FACTOR)
        detail = RemovalDetail(RemovalBasis.FACTOR, factor.value)
        return Figure(yield_t * factor.value, factor.citation), detail
    gaps: tuple[MissingItem, ...] = ()
    if protein is None:
        gaps += ctx.gap(Missing.CRUDE_PROTEIN, **_first_op(main))
    if moisture is None:
        gaps += ctx.gap(Missing.MOISTURE, **_first_op(main))
    if gaps or protein is None or moisture is None:
        return Figure(None, missing=gaps), RemovalDetail(RemovalBasis.MATRIX)
    found = ctx.rules.removal_from_matrix(crop, protein, moisture)
    if isinstance(found, Unknown):
        return Figure(None, missing=ctx.gap(Missing.RULES)), RemovalDetail(RemovalBasis.MATRIX)
    factor_value, cell = found.value
    detail = RemovalDetail(RemovalBasis.MATRIX, factor_value, cell)
    return Figure(yield_t * factor_value, found.citation, found.rule), detail


# ── Helpers ─────────────────────────────────────────────────────────────────


def _weighted(harvests: list[Harvest], name: str) -> Decimal | None:
    """The yield-weighted mean of a harvest property; None unless every harvest has it."""
    pairs: list[tuple[Decimal, Decimal | None]] = []
    for harvest in harvests:
        value = getattr(harvest, name)
        if value is None:
            return None
        pairs.append((value, harvest.yield_t_per_ha))
    if len(pairs) == 1:
        return pairs[0][0]
    weights = [y for _, y in pairs if y is not None]
    total = sum(weights, Decimal(0))
    if not pairs or len(weights) < len(pairs) or total == 0:
        return None
    return sum((v * (y or Decimal(0)) for v, y in pairs), Decimal(0)) / total


def _first_op(harvests: list[Harvest]) -> dict[str, uuid.UUID | None]:
    if not harvests:
        return {}
    return {"operation_id": harvests[0].operation_id, "task_id": harvests[0].task_id}


def _difference(cap: Figure, credit: Figure, irrigation: tuple[MissingItem, ...]) -> Figure:
    if cap.value is None or credit.value is None or irrigation:
        return Figure(None, missing=cap.missing + credit.missing + irrigation)
    return Figure(max(cap.value - credit.value, Decimal(0)), cap.citation)


def _sum(
    credit: Figure, applied: Figure, removal: Figure, irrigation: tuple[MissingItem, ...]
) -> Figure:
    if credit.value is None or applied.value is None or removal.value is None or irrigation:
        missing = credit.missing + applied.missing + removal.missing + irrigation
        return Figure(None, missing=missing)
    return Figure(credit.value + applied.value - removal.value)


def _irrigation(ctx: _Context, settings: Settings) -> tuple[MissingItem, ...]:
    """Irrigation N must be deducted (Abschn. IV); Cropstar cannot do that yet."""
    if settings.irrigates is None:
        return ctx.gap(Missing.IRRIGATION_UNSTATED)
    if settings.irrigates:
        return ctx.gap(Missing.IRRIGATION)
    return ()


def _entered(source: str | None) -> Citation:
    """The cap the Farm entered for a crop the NAPV does not list, with the source it named."""
    return Citation(_FARM, source or "", None)


_FARM = Source("farm", "Betrieb", "Vom Betrieb eingetragen", "", "", "")
_HIGH = (YieldLevel.HIGH1, YieldLevel.HIGH2, YieldLevel.HIGH3)


# ── ÖPUL 16 ─────────────────────────────────────────────────────────────────

_LEGUMES = ("sojabohne", "koernererbse", "ackerbohne")


def _gwa(rules: RuleSet) -> Citation:
    return rules.guidance("ama_gwa", "4.3")


def _by_demand(crop: Crop) -> bool:
    """ÖPUL 16 balances grain legumes and forage with their N demand (AMA-GWA 4.3)."""
    return crop.key in _LEGUMES or crop.kind is CropKind.FORAGE


def _demand(cap: Figure) -> tuple[Figure, RemovalDetail]:
    if cap.value is None:
        return Figure(None, missing=cap.missing), RemovalDetail(RemovalBasis.OEPUL16_DEMAND)
    return Figure(cap.value, cap.citation), RemovalDetail(RemovalBasis.OEPUL16_DEMAND)


def _plus(credit: Figure, carry: Figure) -> Figure:
    if credit.value is None or carry.value is None:
        return Figure(None, missing=credit.missing + carry.missing)
    return Figure(credit.value + carry.value, credit.citation)


def _carry(
    ctx: _Context, settings: Settings, previous: PreviousYear | None
) -> tuple[Figure, CarryBasis | None, tuple[CarryPart, ...], Decimal | None]:
    """N carried from the Predecessors' balances of the year before (SRL 2.16): a balance
    above the threshold, at most the cap, times the farm's factor; area-weighted."""
    plot = ctx.plot
    zero = Decimal(0)
    if not settings.oepul16:
        return Figure(zero), CarryBasis.NOT_PARTICIPATING, (), None
    # A value the Farm entered stands, also where Cropstar lacks the area list of the year.
    if plot.starting_carry is not None:
        return Figure(plot.starting_carry), CarryBasis.STARTING, (), None
    if plot.kg_number is None:
        return Figure(None, missing=ctx.gap(Missing.KG_NUMBER)), None, (), None
    inside = ctx.rules.in_oepul16_area(plot.kg_number)
    if isinstance(inside, Unknown):
        return Figure(None, missing=ctx.gap(Missing.RULES)), None, (), None
    if not inside.value:
        return Figure(zero, inside.citation), CarryBasis.OUTSIDE_AREA, (), None
    if previous is None or not plot.predecessors:
        return Figure(None, missing=ctx.gap(Missing.CARRY_START)), None, (), None
    if not previous.settings.oepul16:
        return Figure(zero), CarryBasis.PREVIOUS_NOT_PARTICIPATING, (), None
    params = previous.rules.oepul16()
    if isinstance(params, Unknown):
        return Figure(None, missing=ctx.gap(Missing.RULES)), None, (), None
    factor = previous.settings.oepul16_factor
    if factor is None:
        return Figure(None, missing=ctx.gap(Missing.OEPUL16_FACTOR)), None, (), None
    parts: list[CarryPart] = []
    gaps: list[MissingItem] = []
    for predecessor in plot.predecessors:
        before = previous.rows.get(predecessor.plot_id)
        if before is not None and before.excluded:
            parts.append(CarryPart(predecessor, None, zero))
            continue
        balance = before.balance_per_ha.value if before else None
        if balance is None:
            gaps += ctx.gap(Missing.PREVIOUS_BALANCE, plot_id=predecessor.plot_id)
            parts.append(CarryPart(predecessor, None, None))
            continue
        parts.append(CarryPart(predecessor, balance, _carried(balance, params.value, factor)))
    if gaps:
        return Figure(None, missing=tuple(gaps)), None, tuple(parts), factor
    shares = sum((p.predecessor.share for p in parts), zero)
    if shares <= 0:
        return Figure(None, missing=ctx.gap(Missing.CARRY_START)), None, tuple(parts), factor
    value = sum((p.predecessor.share * (p.carried or zero) for p in parts), zero) / shares
    return Figure(value, params.citation), CarryBasis.COMPUTED, tuple(parts), factor


def _carried(balance: Decimal, params: Oepul16, factor: Decimal) -> Decimal:
    """What of a balance is carried; without a cap (until 2024) the whole balance."""
    if balance <= params.carry_threshold:
        return Decimal(0)
    if params.carry_cap is None:
        return balance * factor
    return min(balance, params.carry_cap) * factor


def _notices(rules: RuleSet, settings: Settings, balance: Figure) -> tuple[Notice, ...]:
    """ÖPUL 16 consequences of this year's balance; they describe, they do not prescribe."""
    if not settings.oepul16 or balance.value is None:
        return ()
    params = rules.oepul16()
    if isinstance(params, Unknown):
        return ()
    p = params.value
    notices = []
    if balance.value > p.carry_threshold:
        carried = (
            _carried(balance.value, p, settings.oepul16_factor)
            if settings.oepul16_factor is not None
            else None
        )
        notices.append(Notice(NoticeKind.CARRY_OVER, p.carry_threshold, params.citation, carried))
    if balance.value > p.autumn_threshold:
        notices.append(Notice(NoticeKind.AUTUMN_SOWING, p.autumn_threshold, params.citation))
    return tuple(notices)
