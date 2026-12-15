from dataclasses import replace
from decimal import Decimal

import pytest

from cropstar_api.fertilisation_rules import Limit, YieldLevel
from cropstar_api.field_balance import (
    Fertilisation,
    Fertiliser,
    Missing,
    MissingItem,
    PlotIn,
    build,
)
from cropstar_api.models import FertiliserOrigin
from cropstar_api.operation_details import FertilisationUnit
from cropstar_api.whole_farm import CheckResult, FarmSettings, WholeFarm
from cropstar_api.whole_farm import build as whole_farm
from tests.test_field_balance import MANURE, MINERAL, RULES, fertilised, harvest, plot

ARABLE = FarmSettings(organic=True, keeps_animals=False, n_consuming_rotation=False)
CONTRACT_MANURE = replace(MANURE, origin=FertiliserOrigin.CONTRACT)


def pumpkin(*fertilisations: Fertilisation, area: str = "2") -> PlotIn:
    # Ölkürbis niedrig in an Anlage-5 area: cap 55, soy before: credit 0.
    return plot(area=area, harvests=(harvest("0.5"),), fertilisations=fertilisations)


def manured(tonnes: str = "20", fertiliser: Fertiliser = CONTRACT_MANURE) -> Fertilisation:
    return fertilised(fertiliser, tonnes, FertilisationUnit.T_PER_HA)


def decimals(*values: int) -> tuple[Decimal, ...]:
    return tuple(Decimal(v) for v in values)


def report(*plots: PlotIn, settings: FarmSettings = ARABLE) -> WholeFarm:
    return whole_farm(RULES, build(RULES, plots), settings)


def hedge(*fertilisations: Fertilisation) -> PlotIn:
    return plot("360", "GLÖZ HECKE / UFERGEHÖLZ", area="1", fertilisations=fertilisations)


def test_manure_ab_lager_by_category_with_contract_intake_and_the_napv_check() -> None:
    result = report(pumpkin(manured()), hedge())

    (line,) = result.lines
    # 20 t * 5 kg N/t on 2 ha, taken over under contract.
    assert line.by_origin == {FertiliserOrigin.CONTRACT: Decimal(200)}
    assert (result.area_ha, result.fertilised_area_ha) == (Decimal(3), Decimal(2))
    assert (result.manure.kg, result.taken_over.kg, result.animal_n.kg) == decimals(200, 200, 0)
    assert result.napv_manure.result is CheckResult.MET
    assert result.napv_manure.per_ha == Decimal(200) / 3
    assert result.napv_manure.citation is not None
    assert result.napv_manure.citation.ref == "§ 7 Abs. 1"
    # Field-applied after 9 % loss, annually effective half of it.
    assert (result.field_applied.kg, result.effective.kg) == (Decimal(182), Decimal(91))


def test_the_whole_farm_matches_the_field_balance_including_excluded_plots() -> None:
    plots = (pumpkin(manured()), hedge(manured("10")))
    rows = build(RULES, plots).rows

    result = whole_farm(RULES, build(RULES, plots), ARABLE)

    from_rows = sum((r.applied.value * r.plot.area_ha for r in rows if r.applied.value), Decimal(0))
    assert result.effective.kg == from_rows == Decimal("113.75")
    assert result.manure.kg == 250


def test_a_manure_without_origin_is_incomplete_but_still_counted() -> None:
    result = report(pumpkin(manured(fertiliser=MANURE)))

    assert MissingItem(Missing.FERTILISER_ORIGIN, farm_input_id=MANURE.id) in result.missing
    assert result.manure.kg == 200 and result.taken_over.kg == 0
    assert result.lines[0].by_origin == {None: Decimal(200)}


def test_the_napv_and_the_organic_170_kg_checks_stand_apart() -> None:
    heavy = pumpkin(manured("40"), area="1")

    organic = report(heavy)
    conventional = report(heavy, settings=replace(ARABLE, organic=False))
    unstated = report(heavy, settings=replace(ARABLE, organic=None))

    assert organic.organic_manure is not None and organic.napv_manure.citation is not None
    assert organic.organic_manure.citation is not None
    assert organic.organic_manure.citation.source.id == "eu_organic"
    assert organic.napv_manure.citation.source.id == "napv"
    # 40 t * 5 kg N/t = 200 kg N on 1 ha: 30 above 170, in both.
    assert organic.napv_manure.exceeded_by == organic.organic_manure.exceeded_by == 30
    assert conventional.organic_manure is None
    assert unstated.organic_manure is not None
    assert unstated.organic_manure.result is CheckResult.NOT_ASSESSABLE
    assert MissingItem(Missing.ORGANIC_UNSTATED) in unstated.missing


@pytest.mark.parametrize(
    ("rotation", "limit", "result"),
    [
        (False, Limit.WRG, CheckResult.EXCEEDED),
        (True, Limit.WRG_N_CONSUMING, CheckResult.MET),
        (None, Limit.WRG, CheckResult.NOT_ASSESSABLE),
    ],
)
def test_the_water_law_threshold_follows_the_n_consuming_rotation(
    rotation: bool | None, limit: Limit, result: CheckResult
) -> None:
    # 2000 kg at 10 % N = 200 kg N/ha field-applied, no application loss.
    mineral = fertilised(MINERAL, "2000", FertilisationUnit.KG_PER_HA)
    settings = replace(ARABLE, organic=False, n_consuming_rotation=rotation)

    wrg = report(pumpkin(mineral, area="1"), settings=settings).wrg

    assert (wrg.limit, wrg.result) == (limit, result)
    if result is CheckResult.EXCEEDED:
        assert wrg.exceeded_by == 25
    if rotation is None:
        assert wrg.missing == (MissingItem(Missing.ROTATION_UNSTATED),)


def test_mineral_n_is_named_on_an_organic_farm_only() -> None:
    mineral = fertilised(MINERAL, "100", FertilisationUnit.KG_PER_HA)

    organic = report(pumpkin(mineral))
    conventional = report(pumpkin(mineral), settings=replace(ARABLE, organic=False))

    (use,) = organic.mineral_on_organic
    assert use.kg == 20
    assert organic.mineral_citation is not None
    assert organic.mineral_citation.ref == "Anhang II Teil I Nr. 1.9.8"
    assert conventional.mineral_on_organic == ()


@pytest.mark.parametrize(
    ("animals", "missing"), [(True, Missing.ANIMAL_N), (None, Missing.ANIMALS_UNSTATED)]
)
def test_with_animals_or_unstated_the_manure_checks_cannot_be_assessed(
    animals: bool | None, missing: Missing
) -> None:
    result = report(pumpkin(manured()), settings=replace(ARABLE, keeps_animals=animals))

    assert result.napv_manure.result is CheckResult.NOT_ASSESSABLE
    assert result.organic_manure is not None
    assert result.organic_manure.result is CheckResult.NOT_ASSESSABLE
    assert MissingItem(missing) in result.missing
    # What was applied is still known.
    assert result.manure.kg == 200


def test_caps_per_crop_and_the_farm_wide_comparison() -> None:
    result = report(pumpkin(manured()), pumpkin(area="3"), hedge())

    (crop,) = result.crops
    assert (crop.label, crop.yield_level, crop.plots) == ("Ölkürbis", YieldLevel.LOW, 2)
    assert (crop.area_ha, crop.cap, crop.credit, crop.carry) == decimals(5, 55, 0, 0)
    assert crop.allowed_kg == 275
    demand = result.demand
    assert (demand.caps_kg, demand.demand_kg, demand.effective_kg) == decimals(275, 275, 91)
    assert (demand.balance_kg, demand.result) == (Decimal(-184), CheckResult.MET)


def test_an_incomplete_application_leaves_the_totals_not_assessable() -> None:
    unknown_amount = fertilised(CONTRACT_MANURE, None, FertilisationUnit.T_PER_HA)

    result = report(pumpkin(unknown_amount))

    assert result.lines == ()
    assert result.manure.kg is None and result.effective.kg is None
    assert result.napv_manure.result is CheckResult.NOT_ASSESSABLE
    assert result.demand.result is CheckResult.NOT_ASSESSABLE
    assert (
        MissingItem(
            Missing.AMOUNT, operation_id=unknown_amount.operation_id, task_id=unknown_amount.task_id
        )
        in result.missing
    )
