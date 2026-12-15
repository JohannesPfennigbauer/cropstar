"""The whole-farm report (_gesamtbetriebliche Aufzeichnungen_, NAPV § 8 Abs. 1) of one Harvest
Year, built from the field balance so that both parts always agree.

It sums what the field balance knows per Plot: the agricultural area and the area fertilised
(Z 1); the N of manure "ab Lager" by category and origin, and the NAPV 170 kg check on it
(Z 2, § 7 Abs. 1); field-applied N after application losses with the water-law thresholds
(Z 3, WRG § 32 Abs. 2 lit. f); annually effective N (Z 3); and the caps per crop less
carry-over and predecessor credit (Z 5) with the farm-wide comparison. For organic Farms the
EU organic 170 kg figure for manure of animal origin stands as its own check, and a mineral N
fertiliser is named with its source. Nothing is judged admissible.

Only applications are recorded in Cropstar, so manure taken over (Z 2 b) is what was applied
from a contract, and N from the Farm's own animals (Anlage 4) is not supported: a Farm with
animals sees the manure checks as "cannot be assessed". Plots excluded from the field balance
(hedges, other areas) count with their area and what was applied on them.

Pure: the field balance and the Farm Year Settings in, the report out.
"""

import enum
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from decimal import Decimal

from cropstar_api.fertilisation_rules import (
    Citation,
    FarmLimit,
    Limit,
    RuleSet,
    Unknown,
    Value,
    YieldLevel,
)
from cropstar_api.field_balance import (
    AppliedPart,
    FieldBalance,
    Missing,
    MissingItem,
    PlotIn,
    Row,
)
from cropstar_api.models import FertiliserCategory, FertiliserOrigin

ZERO = Decimal(0)


@dataclass(frozen=True)
class FarmSettings:
    """The Farm Year Settings the whole-farm report depends on; None means not stated."""

    organic: bool | None = None
    keeps_animals: bool | None = None
    n_consuming_rotation: bool | None = None


class CheckResult(enum.StrEnum):
    MET = "met"
    EXCEEDED = "exceeded"
    NOT_ASSESSABLE = "not_assessable"


@dataclass(frozen=True)
class Amount:
    """kg N on the whole farm, or None with what is missing."""

    kg: Decimal | None
    missing: tuple[MissingItem, ...] = ()


@dataclass(frozen=True)
class CategoryLine:
    """The N of one fertiliser category applied on the farm, kg N."""

    category: FertiliserCategory
    # Counts as Wirtschaftsdünger for the NAPV 170 kg check.
    manure: bool
    # N as the Farm Input states it (ab Lager for manure), by origin; None = origin not stated.
    by_origin: dict[FertiliserOrigin | None, Decimal]
    ab_lager: Decimal
    # The legal factors; None for other organic fertilisers, which have none.
    application_loss: Decimal | None
    field_applied: Decimal
    annual_availability: Decimal | None
    effective: Decimal
    citation: Citation | None


@dataclass(frozen=True)
class Check:
    """A limit per ha agricultural area: met, exceeded by how much, or not assessable."""

    limit: Limit
    kg: Decimal | None
    per_ha: Decimal | None
    limit_kg_n_per_ha: Decimal | None
    result: CheckResult
    # kg N per ha above the limit.
    exceeded_by: Decimal | None
    citation: Citation | None
    missing: tuple[MissingItem, ...]


@dataclass(frozen=True)
class CropCap:
    """The caps of one crop and yield level (NAPV § 8 Abs. 1 Z 5), kg N per ha and in total."""

    crop_key: str | None
    label: str
    yield_level: YieldLevel | None
    area_ha: Decimal
    plots: int
    cap: Decimal | None
    # Area-weighted over the crop's Plots.
    carry: Decimal | None
    credit: Decimal | None
    # Cap less carry-over and credit over the crop's area.
    allowed_kg: Decimal | None
    missing: tuple[MissingItem, ...]


@dataclass(frozen=True)
class FarmDemand:
    """Annually effective N against the sum of caps less carry-over and predecessor credits."""

    caps_kg: Decimal | None
    carry_kg: Decimal | None
    credit_kg: Decimal | None
    demand_kg: Decimal | None
    effective_kg: Decimal | None
    balance_kg: Decimal | None
    result: CheckResult
    missing: tuple[MissingItem, ...]


@dataclass(frozen=True)
class MineralUse:
    plot: PlotIn
    part: AppliedPart
    # kg N on the Plot.
    kg: Decimal


@dataclass(frozen=True)
class WholeFarm:
    harvest_year: int
    area_ha: Decimal
    fertilised_area_ha: Decimal
    lines: tuple[CategoryLine, ...]
    # N from the Farm's own animals (Z 2 a): 0 without animals.
    animal_n: Amount
    # Manure taken over under contract (Z 2 b), from what was applied.
    taken_over: Amount
    # Manure N ab Lager applied (Z 2 c).
    manure: Amount
    napv_manure: Check
    # Only for organic Farms; None when the Farm is stated not to be organic.
    organic_manure: Check | None
    field_applied: Amount
    wrg: Check
    effective: Amount
    crops: tuple[CropCap, ...]
    demand: FarmDemand
    # Organic Farms only: mineral N fertilisers applied, with the rule that bans them.
    mineral_on_organic: tuple[MineralUse, ...]
    mineral_citation: Citation | None
    # Everything that keeps a figure from being assessed, once each.
    missing: tuple[MissingItem, ...]


def build(rules: RuleSet, balance: FieldBalance, settings: FarmSettings) -> WholeFarm:
    rows = balance.rows
    applications = [(row, part) for row in rows for part in row.applied_parts]
    incomplete = _unique(
        item for row in rows if row.applied.value is None for item in row.applied.missing
    )
    manure_limit = rules.farm_limit(Limit.NAPV_MANURE)
    manure_categories = (
        manure_limit.value.categories if isinstance(manure_limit, Value) else frozenset()
    )
    lines = () if incomplete else _lines(applications, manure_categories)
    area = sum((row.plot.area_ha for row in rows), ZERO)

    animal_n = _animal_n(settings)
    manure = _sum_lines(lines, manure_limit, incomplete, lambda line: line.ab_lager)
    taken_over = _sum_lines(
        lines,
        manure_limit,
        incomplete,
        lambda line: line.by_origin.get(FertiliserOrigin.CONTRACT, ZERO),
    )
    origin_gaps = _unique(
        MissingItem(Missing.FERTILISER_ORIGIN, farm_input_id=part.fertilisation.fertiliser.id)
        for _, part in applications
        if part.fertilisation.fertiliser is not None
        and part.fertilisation.fertiliser.origin is None
        and part.fertilisation.fertiliser.category in manure_categories
    )
    with_animals = _plus(manure, animal_n)
    napv = _check(Limit.NAPV_MANURE, manure_limit, with_animals, area)
    organic = _organic_check(rules, settings, with_animals, area)
    field_applied = _sum_lines(lines, None, incomplete, lambda line: line.field_applied)
    effective = _sum_lines(lines, None, incomplete, lambda line: line.effective)
    wrg = _wrg_check(rules, settings, field_applied, area)
    crops = _crops(rows)
    demand = _demand(rows, effective)
    mineral, mineral_citation = _mineral_on_organic(rules, settings, applications)

    every = (
        *incomplete,
        *origin_gaps,
        *napv.missing,
        *(organic.missing if organic else ()),
        *wrg.missing,
        *demand.missing,
        *(item for crop in crops for item in crop.missing),
    )
    return WholeFarm(
        harvest_year=balance.harvest_year,
        area_ha=area,
        fertilised_area_ha=sum((row.plot.area_ha for row in rows if row.plot.fertilisations), ZERO),
        lines=lines,
        animal_n=animal_n,
        taken_over=taken_over,
        manure=manure,
        napv_manure=napv,
        organic_manure=organic,
        field_applied=field_applied,
        wrg=wrg,
        effective=effective,
        crops=crops,
        demand=demand,
        mineral_on_organic=mineral,
        mineral_citation=mineral_citation,
        missing=_unique(every),
    )


def _lines(
    applications: list[tuple[Row, AppliedPart]], manure: frozenset[FertiliserCategory]
) -> tuple[CategoryLine, ...]:
    found: dict[FertiliserCategory, CategoryLine] = {}
    for row, part in applications:
        fertiliser = part.fertilisation.fertiliser
        assert fertiliser is not None and fertiliser.category is not None
        assert part.total_n is not None and part.effective_n is not None
        area = row.plot.area_ha
        ab_lager = part.total_n * area
        loss = part.factors.application_loss if part.factors else None
        # Other organic fertilisers have no legal application loss: all of their N reaches the
        # field (Auslegung Cropstar).
        field_applied = ab_lager * (1 - loss) if loss is not None else ab_lager
        effective = part.effective_n * area
        line = found.get(fertiliser.category)
        by_origin = dict(line.by_origin) if line else {}
        by_origin[fertiliser.origin] = by_origin.get(fertiliser.origin, ZERO) + ab_lager
        found[fertiliser.category] = CategoryLine(
            category=fertiliser.category,
            manure=fertiliser.category in manure,
            by_origin=by_origin,
            ab_lager=(line.ab_lager if line else ZERO) + ab_lager,
            application_loss=loss,
            field_applied=(line.field_applied if line else ZERO) + field_applied,
            annual_availability=part.factors.annual_availability if part.factors else None,
            effective=(line.effective if line else ZERO) + effective,
            citation=part.citation,
        )
    order = list(FertiliserCategory)
    return tuple(sorted(found.values(), key=lambda line: order.index(line.category)))


def _sum_lines(
    lines: tuple[CategoryLine, ...],
    limit: Value[FarmLimit] | Unknown | None,
    incomplete: tuple[MissingItem, ...],
    value: Callable[[CategoryLine], Decimal],
) -> Amount:
    if incomplete:
        return Amount(None, incomplete)
    if isinstance(limit, Unknown):
        return Amount(None, (MissingItem(Missing.RULES),))
    counted = [line for line in lines if limit is None or line.category in limit.value.categories]
    return Amount(sum((value(line) for line in counted), ZERO))


def _animal_n(settings: FarmSettings) -> Amount:
    if settings.keeps_animals is None:
        return Amount(None, (MissingItem(Missing.ANIMALS_UNSTATED),))
    if settings.keeps_animals:
        return Amount(None, (MissingItem(Missing.ANIMAL_N),))
    return Amount(ZERO)


def _plus(a: Amount, b: Amount) -> Amount:
    if a.kg is None or b.kg is None:
        return Amount(None, _unique((*a.missing, *b.missing)))
    return Amount(a.kg + b.kg)


def _check(limit: Limit, rule: Value[FarmLimit] | Unknown, amount: Amount, area: Decimal) -> Check:
    if isinstance(rule, Unknown):
        return Check(
            limit,
            amount.kg,
            None,
            None,
            CheckResult.NOT_ASSESSABLE,
            None,
            None,
            (MissingItem(Missing.RULES),),
        )
    figure = rule.value.kg_n_per_ha
    assert figure is not None
    if amount.kg is None or area <= 0:
        return Check(
            limit,
            None,
            None,
            figure,
            CheckResult.NOT_ASSESSABLE,
            None,
            rule.citation,
            amount.missing,
        )
    per_ha = amount.kg / area
    over = per_ha - figure
    result = CheckResult.EXCEEDED if over > 0 else CheckResult.MET
    return Check(
        limit, amount.kg, per_ha, figure, result, over if over > 0 else None, rule.citation, ()
    )


def _organic_check(
    rules: RuleSet, settings: FarmSettings, manure: Amount, area: Decimal
) -> Check | None:
    if settings.organic is False:
        return None
    rule = rules.farm_limit(Limit.ORGANIC_MANURE)
    if settings.organic is None:
        manure = Amount(None, (MissingItem(Missing.ORGANIC_UNSTATED), *manure.missing))
    return _check(Limit.ORGANIC_MANURE, rule, manure, area)


def _wrg_check(
    rules: RuleSet, settings: FarmSettings, field_applied: Amount, area: Decimal
) -> Check:
    if settings.n_consuming_rotation is None:
        missing = (MissingItem(Missing.ROTATION_UNSTATED), *field_applied.missing)
        rule = rules.farm_limit(Limit.WRG)
        return _check(Limit.WRG, rule, Amount(None, missing), area)
    limit = Limit.WRG_N_CONSUMING if settings.n_consuming_rotation else Limit.WRG
    return _check(limit, rules.farm_limit(limit), field_applied, area)


def _crops(rows: tuple[Row, ...]) -> tuple[CropCap, ...]:
    groups: dict[tuple[str, YieldLevel | None, Decimal | None], list[Row]] = {}
    for row in rows:
        if row.excluded:
            continue
        key = row.crop.key if row.crop else f"land_use:{row.plot.land_use_code}"
        groups.setdefault((key, row.yield_level, row.cap.value), []).append(row)
    return tuple(_crop_cap(group) for group in groups.values())


def _crop_cap(rows: list[Row]) -> CropCap:
    first = rows[0]
    area = sum((row.plot.area_ha for row in rows), ZERO)
    missing = _unique(
        item
        for row in rows
        for figure in (row.cap, row.credit, row.carry, row.allowed)
        for item in figure.missing
    )
    return CropCap(
        crop_key=first.crop.key if first.crop else None,
        label=first.crop.label if first.crop else first.plot.land_use_name,
        yield_level=first.yield_level,
        area_ha=area,
        plots=len(rows),
        cap=first.cap.value,
        carry=_weighted(rows, lambda row: row.carry.value, area),
        credit=_weighted(rows, lambda row: row.credit.value, area),
        allowed_kg=_total(rows, lambda row: row.allowed.value),
        missing=missing,
    )


def _weighted(
    rows: list[Row], value: Callable[[Row], Decimal | None], area: Decimal
) -> Decimal | None:
    total = _total(rows, value)
    if total is None or area <= 0:
        return None
    return total / area


def _total(rows: Iterable[Row], value: Callable[[Row], Decimal | None]) -> Decimal | None:
    sum_ = ZERO
    for row in rows:
        figure = value(row)
        if figure is None:
            return None
        sum_ += figure * row.plot.area_ha
    return sum_


def _demand(rows: tuple[Row, ...], effective: Amount) -> FarmDemand:
    balanced = [row for row in rows if not row.excluded]
    caps = _total(balanced, lambda row: row.cap.value)
    carry = _total(balanced, lambda row: row.carry.value)
    credit = _total(balanced, lambda row: row.credit.value)
    allowed = _total(balanced, lambda row: row.allowed.value)
    missing = _unique(
        (
            *(item for row in balanced for item in row.allowed.missing),
            *effective.missing,
        )
    )
    if allowed is None or effective.kg is None:
        return FarmDemand(
            caps, carry, credit, allowed, effective.kg, None, CheckResult.NOT_ASSESSABLE, missing
        )
    balance = effective.kg - allowed
    result = CheckResult.EXCEEDED if balance > 0 else CheckResult.MET
    return FarmDemand(caps, carry, credit, allowed, effective.kg, balance, result, ())


def _mineral_on_organic(
    rules: RuleSet, settings: FarmSettings, applications: list[tuple[Row, AppliedPart]]
) -> tuple[tuple[MineralUse, ...], Citation | None]:
    if not settings.organic:
        return (), None
    rule = rules.farm_limit(Limit.ORGANIC_MINERAL_N)
    if isinstance(rule, Unknown):
        return (), None
    uses = tuple(
        MineralUse(row.plot, part, (part.total_n or ZERO) * row.plot.area_ha)
        for row, part in applications
        if part.fertilisation.fertiliser is not None
        and part.fertilisation.fertiliser.category in rule.value.categories
    )
    return uses, rule.citation


def _unique(items: Iterable[MissingItem]) -> tuple[MissingItem, ...]:
    return tuple(dict.fromkeys(items))
