import csv
from decimal import Decimal
from importlib.resources import files

import pytest

from cropstar_api.fertilisation_rules import (
    AreaType,
    Gap,
    LandUseStatus,
    Limit,
    MatrixCell,
    Rule,
    Unknown,
    Value,
    Variant,
    YieldLevel,
    reviews,
    rules_for,
)
from cropstar_api.land_use import land_use_names
from cropstar_api.models import FertiliserCategory

RULES = rules_for(2026)
WHEAT = RULES.crop("weizen_lt14")


def test_caps_follow_crop_yield_level_and_area_type() -> None:
    standard = RULES.cap(WHEAT, AreaType.STANDARD, YieldLevel.HIGH1)
    anlage5 = RULES.cap(WHEAT, AreaType.ANLAGE5, YieldLevel.HIGH1)

    assert isinstance(standard, Value) and standard.value == 170
    assert isinstance(anlage5, Value) and anlage5.value == 150
    assert anlage5.citation.ref == "Anlage 3 Abschn. I Tab. 2"
    assert "NAPV" in anlage5.citation.source.citation


def test_soy_has_no_cap_unless_the_footnote_conditions_apply() -> None:
    soy = RULES.crop("sojabohne")

    base = RULES.cap(soy, AreaType.ANLAGE5)
    conditional = RULES.cap(soy, AreaType.ANLAGE5, conditional=True)

    assert isinstance(base, Value) and base.value == 0
    assert isinstance(conditional, Value) and conditional.value == 50
    assert conditional.citation.note and "beimpftem" in conditional.citation.note


@pytest.mark.parametrize(
    ("tonnes", "level"),
    [
        ("4.99", YieldLevel.LOW),
        ("5", YieldLevel.MEDIUM),
        ("6", YieldLevel.MEDIUM),
        ("6.01", YieldLevel.HIGH1),
        ("9", YieldLevel.HIGH2),
        ("9.01", YieldLevel.HIGH3),
    ],
)
def test_yield_bands_exclude_the_low_bound_and_include_the_others(
    tonnes: str, level: YieldLevel
) -> None:
    found = RULES.yield_level(WHEAT, Decimal(tonnes))

    assert isinstance(found, Value)
    assert (found.value, found.rule) == (level, Rule.YIELD_BANDS)


def test_crops_with_three_yield_levels_end_at_hoch_1() -> None:
    pumpkin = RULES.crop("oelkuerbis")

    levels = [RULES.yield_level(pumpkin, Decimal(t)) for t in ("0.5", "0.8", "0.81")]

    assert [level.value for level in levels if isinstance(level, Value)] == [
        YieldLevel.LOW,
        YieldLevel.MEDIUM,
        YieldLevel.HIGH1,
    ]


@pytest.mark.parametrize(
    ("protein", "moisture", "cell", "factor"),
    [
        ("13.0", "14", ("13.0", "14"), "19.6"),
        ("11.0", "12.5", ("11.0", "13"), "16.8"),
        ("10.5", "12.5", ("11.0", "13"), "16.8"),
        ("9.0", "11.5", ("11.0", "12"), "17.0"),
        ("12.3", "16.6", ("12.5", "16"), "18.4"),
    ],
)
def test_wheat_removal_takes_the_nearest_cell_clamped_to_the_table(
    protein: str, moisture: str, cell: tuple[str, str], factor: str
) -> None:
    found = RULES.removal_from_matrix(WHEAT, Decimal(protein), Decimal(moisture))

    assert isinstance(found, Value)
    assert found.value == (Decimal(factor), MatrixCell(Decimal(cell[0]), Decimal(cell[1])))
    assert found.rule is Rule.NEAREST_CELL


def test_malting_barley_has_its_own_column() -> None:
    barley = RULES.crop("sommerbraugerste")

    found = RULES.removal_from_matrix(barley, Decimal("10.5"), Decimal("12"))

    assert isinstance(found, Value) and found.value[0] == Decimal("14.8")
    assert found.citation.ref.endswith("Spalte 2")


def test_maize_removal_depends_on_the_yield_level_and_above_15_t() -> None:
    maize = RULES.crop("koernermais")

    def factor(tonnes: str) -> Decimal:
        level = RULES.yield_level(maize, Decimal(tonnes))
        assert isinstance(level, Value)
        found = RULES.removal_factor(maize, level.value, Decimal(tonnes))
        assert isinstance(found, Value)
        return found.value

    assert [factor(t) for t in ("8", "9", "11", "13", "14", "16")] == [
        Decimal(13),
        Decimal("12.5"),
        Decimal("12.5"),
        Decimal(12),
        Decimal("11.5"),
        Decimal(11),
    ]


def test_land_uses_map_to_crops_variants_or_say_why_not() -> None:
    soy = RULES.land_use("308")
    wheat = RULES.land_use("138")
    lentils = RULES.land_use("627")
    mixture = RULES.land_use("638")
    hedge = RULES.land_use("360")
    other_arable = RULES.land_use("661")

    assert isinstance(soy, Value) and soy.value.crop is not None
    assert soy.value.crop.key == "sojabohne"
    assert isinstance(wheat, Value) and wheat.value.variant is Variant.WHEAT_QUALITY
    assert isinstance(lentils, Value) and lentils.value.crop is not None
    assert lentils.citation.source.id == "ama_dw"
    assert isinstance(mixture, Value) and mixture.value.status is LandUseStatus.NOT_LISTED
    assert isinstance(hedge, Value) and hedge.value.status is LandUseStatus.EXCLUDED
    assert isinstance(other_arable, Value) and other_arable.value.status is LandUseStatus.EXCLUDED
    assert RULES.land_use("999") == Unknown(Gap.NO_MAPPING)


def test_kg_numbers_decide_the_area_type() -> None:
    inside = RULES.area_type(13029)
    outside = RULES.area_type(99999)

    assert isinstance(inside, Value) and inside.value is AreaType.ANLAGE5
    assert inside.citation.ref == "Anlage 5"
    assert isinstance(outside, Value) and outside.value is AreaType.STANDARD


def test_the_oepul_16_area_list_was_enlarged_from_application_year_2025() -> None:
    inside = rules_for(2024).in_oepul16_area(13029)
    added = 51103
    assert isinstance(inside, Value) and inside.value is True
    assert inside.citation.source.id == "srl_oepul_2023"
    assert rules_for(2024).in_oepul16_area(added) == Value(False, inside.citation)
    found = rules_for(2025).in_oepul16_area(added)
    assert isinstance(found, Value) and found.value is True
    assert rules_for(2022).in_oepul16_area(13029) == Unknown(Gap.OUTSIDE_VALIDITY)


def test_fertiliser_factors_come_from_the_napv_and_other_organic_has_none() -> None:
    manure = RULES.fertiliser_factors(FertiliserCategory.SOLID_MANURE)

    assert isinstance(manure, Value)
    assert (manure.value.application_loss, manure.value.annual_availability) == (
        Decimal("0.09"),
        Decimal("0.50"),
    )
    assert manure.citation.ref == "§ 1 Abs. 2 Z 14"
    assert RULES.fertiliser_factors(FertiliserCategory.OTHER_ORGANIC) == Unknown(Gap.NO_FACTOR)


def test_years_outside_every_rules_validity_are_unknown() -> None:
    old = rules_for(2022)

    assert old.cap(WHEAT, AreaType.STANDARD, YieldLevel.LOW) == Unknown(Gap.OUTSIDE_VALIDITY)
    assert old.land_use("138") == Unknown(Gap.OUTSIDE_VALIDITY)
    assert old.area_type(13029) == Unknown(Gap.OUTSIDE_VALIDITY)
    assert old.sources() == ()


def test_every_rule_row_names_a_known_source_and_validity() -> None:
    assert [s.id for s in RULES.sources()] == ["napv", "srl_oepul", "ama_dw", "eu_organic", "wrg"]
    for source in RULES.sources():
        assert source.url.startswith("https://")
        assert source.retrieved_on


def test_farm_limits_name_their_source_and_what_counts() -> None:
    napv = RULES.farm_limit(Limit.NAPV_MANURE)
    organic = RULES.farm_limit(Limit.ORGANIC_MANURE)
    mineral = RULES.farm_limit(Limit.ORGANIC_MINERAL_N)

    assert isinstance(napv, Value) and napv.value.kg_n_per_ha == 170
    assert FertiliserCategory.MINERAL not in napv.value.categories
    assert isinstance(organic, Value) and organic.citation.source.id == "eu_organic"
    assert napv.citation.source.id == "napv"
    assert isinstance(mineral, Value) and mineral.value.kg_n_per_ha is None
    assert rules_for(2022).farm_limit(Limit.WRG) == Unknown(Gap.OUTSIDE_VALIDITY)


def test_the_rules_hold_from_2023_to_2027_and_change_where_the_law_changed() -> None:
    for year in range(2023, 2028):
        rules = rules_for(year)
        cap = rules.cap(WHEAT, AreaType.ANLAGE5, YieldLevel.LOW)
        assert isinstance(cap, Value) and cap.value == 95, year
        assert isinstance(rules.oepul16(), Value), year
    assert rules_for(2028).cap(WHEAT, AreaType.ANLAGE5, YieldLevel.LOW) == Unknown(
        Gap.OUTSIDE_VALIDITY
    )
    before, after = rules_for(2024).oepul16(), rules_for(2025).oepul16()
    assert isinstance(before, Value) and isinstance(after, Value)
    assert (before.value.carry_threshold, before.value.carry_cap) == (Decimal(10), None)
    assert (after.value.carry_threshold, after.value.carry_cap) == (Decimal(20), Decimal(100))


@pytest.mark.parametrize("year", [2024, 2025, 2026, 2027])
def test_every_arable_land_use_maps_to_a_crop_or_says_it_is_not_listed(year: int) -> None:
    hcat = files("cropstar_api.land_use").joinpath("ama_hcat.csv").read_text("utf-8")
    arable = [
        row["ama_code"]
        for row in csv.DictReader(hcat.splitlines())
        if row["hcat_code"].startswith(("3301", "3308"))
    ]
    rules = rules_for(year)

    unmapped = [code for code in arable if not isinstance(rules.land_use(code), Value)]

    assert len(arable) > 150 and unmapped == []
    for code in arable:
        rule = rules.land_use(code)
        assert isinstance(rule, Value)
        assert rule.value.status is not LandUseStatus.CROP or rule.value.crop is not None
        assert code in land_use_names()


def test_every_rule_file_has_its_check_recorded_for_2024_to_2027() -> None:
    checked = {r.file for r in reviews() if r.valid_from <= 2024 and r.valid_to >= 2027}
    data = {
        "caps.csv",
        "yield_bands.csv",
        "predecessor_credits.csv",
        "removal_factors.csv",
        "removal_matrix.csv",
        "fertiliser_categories.csv",
        "areas.csv",
        "oepul16.csv",
        "land_uses.csv",
        "farm_limits.csv",
    }

    assert data <= checked
    assert all(r.machine_check for r in reviews())
