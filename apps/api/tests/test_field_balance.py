import uuid
from dataclasses import replace
from decimal import Decimal
from typing import Any

from cropstar_api.fertilisation_rules import AreaType, YieldLevel, rules_for
from cropstar_api.field_balance import (
    AppliedBasis,
    CarryBasis,
    CoverCropCredit,
    CreditBasis,
    CropBasis,
    DeviationKind,
    Fertilisation,
    Fertiliser,
    Harvest,
    LevelBasis,
    Missing,
    MissingItem,
    NoticeKind,
    PlotIn,
    Predecessor,
    PreviousYear,
    RemovalBasis,
    Row,
    Settings,
    build,
)
from cropstar_api.models import FarmInputUnit, FertiliserCategory, ValueSource
from cropstar_api.operation_details import FertilisationUnit

RULES = rules_for(2026)
# In NAPV Anlage 5 (Neudorf bei Staatz) and not (an invented number).
ANLAGE5_KG = 13029
OTHER_KG = 99999

MANURE = Fertiliser(
    id=uuid.uuid4(),
    name="Rindermist",
    category=FertiliserCategory.SOLID_MANURE,
    unit=FarmInputUnit.TONNE,
    total_n=Decimal("5.0"),
    available_n=Decimal("2.0"),
    value_source=ValueSource.STANDARD_VALUE,
)
PELLETS = Fertiliser(
    id=uuid.uuid4(),
    name="Haarmehlpellets",
    category=FertiliserCategory.OTHER_ORGANIC,
    unit=FarmInputUnit.HUNDRED_KG,
    total_n=Decimal("13.0"),
    available_n=Decimal("6.5"),
    value_source=ValueSource.MANUFACTURER,
)


def predecessor(code: str, name: str, share: str = "1", *harvests: Harvest) -> Predecessor:
    return Predecessor(
        plot_id=uuid.uuid4(),
        harvest_year=2025,
        field_number=1,
        plot_number=1,
        land_use_code=code,
        land_use_name=name,
        share=Decimal(share),
        harvests=harvests,
    )


def harvest(
    tonnes: str | None,
    *,
    product: str = "grain",
    moisture: str | None = None,
    protein: str | None = None,
) -> Harvest:
    return Harvest(
        operation_id=uuid.uuid4(),
        task_id=uuid.uuid4(),
        performed_on=None,
        product=product,
        yield_t_per_ha=Decimal(tonnes) if tonnes is not None else None,
        moisture_percent=Decimal(moisture) if moisture is not None else None,
        crude_protein_percent=Decimal(protein) if protein is not None else None,
    )


def fertilised(
    fertiliser: Fertiliser | None, amount: str | None, unit: FertilisationUnit
) -> Fertilisation:
    return Fertilisation(
        operation_id=uuid.uuid4(),
        task_id=uuid.uuid4(),
        performed_on=None,
        fertiliser=fertiliser,
        amount=Decimal(amount) if amount is not None else None,
        unit=unit,
    )


SOY_BEFORE = predecessor("308", "SOJABOHNEN")


def plot(
    code: str = "751",
    name: str = "ÖLKÜRBIS",
    *,
    area: str = "2",
    kg: int | None = ANLAGE5_KG,
    predecessors: tuple[Predecessor, ...] = (SOY_BEFORE,),
    harvests: tuple[Harvest, ...] = (),
    fertilisations: tuple[Fertilisation, ...] = (),
    cover_crops: tuple[uuid.UUID, ...] = (),
) -> PlotIn:
    return PlotIn(
        id=uuid.uuid4(),
        field_id=uuid.uuid4(),
        field_number=1,
        number=1,
        land_use_code=code,
        land_use_name=name,
        area_ha=Decimal(area),
        kg_number=kg,
        predecessors=predecessors,
        harvests=harvests,
        fertilisations=fertilisations,
        cover_crops=cover_crops,
    )


def row(p: PlotIn) -> Row:
    (only,) = build(RULES, [p]).rows
    return only


def wheat(**changes: Any) -> PlotIn:
    base = plot("138", "WINTERWEICHWEIZEN", harvests=(harvest("4.0", moisture="13", protein="11"),))
    return replace(base, **changes)


def test_a_wheat_field_in_an_anlage_5_area_is_balanced_like_the_law_says() -> None:
    result = row(wheat(fertilisations=(fertilised(MANURE, "20", FertilisationUnit.T_PER_HA),)))

    assert result.crop is not None and result.crop.key == "weizen_lt14"
    assert result.crop_basis is CropBasis.CRUDE_PROTEIN
    assert result.area_type is AreaType.ANLAGE5
    assert result.yield_level is YieldLevel.LOW
    assert result.cap.value == 95
    assert result.credit.value == 0
    # 20 t * 5 kg N * (1 - 0.09) * 0.5
    assert result.applied.value == Decimal("45.5")
    # 4 t * 16.8 kg N/t (Tab. 2, 11 % RP, 13 % moisture)
    assert result.removal.value == Decimal("67.2")
    assert result.balance_per_ha.value == Decimal("-21.7")
    assert result.balance_per_plot.value == Decimal("-43.4")
    assert result.exceeded_by is None
    assert result.missing == ()


def test_outside_anlage_5_table_1_applies() -> None:
    result = row(wheat(kg_number=OTHER_KG))

    assert (result.area_type, result.cap.value) == (AreaType.STANDARD, Decimal(105))


def test_a_field_without_kg_number_has_no_cap_and_says_so() -> None:
    result = row(wheat(kg_number=None))

    assert result.cap.value is None
    assert MissingItem(Missing.KG_NUMBER) in result.cap.missing
    assert MissingItem(Missing.KG_NUMBER) in result.missing
    # What does not depend on the area is still there.
    assert result.removal.value == Decimal("67.2")


def test_high_protein_wheat_counts_as_quality_wheat() -> None:
    result = row(wheat(harvests=(harvest("4.0", moisture="13", protein="14.2"),)))

    assert result.crop is not None and result.crop.key == "weizen_ge14"
    assert result.yield_level is YieldLevel.MEDIUM


def test_missing_protein_or_moisture_never_becomes_zero() -> None:
    harvested = harvest("4.0", moisture=None, protein=None)
    result = row(wheat(harvests=(harvested,)))

    assert result.crop is None
    assert result.removal.value is None and result.balance_per_ha.value is None
    assert result.balance_per_plot.value is None
    whats = {item.what for item in result.missing}
    assert Missing.CRUDE_PROTEIN in whats
    assert next(i for i in result.missing if i.what is Missing.CRUDE_PROTEIN).operation_id == (
        harvested.operation_id
    )


def test_maize_removal_follows_its_yield_level() -> None:
    result = row(plot("105", "KÖRNERMAIS", harvests=(harvest("14"),)))

    assert result.yield_level is YieldLevel.HIGH3
    assert result.removal_detail.factor_kg_n_per_t == Decimal("11.5")
    assert result.removal.value == Decimal("161.0")


def test_crops_without_removal_factor_are_balanced_against_the_cap_of_the_achieved_level() -> None:
    result = row(plot(harvests=(harvest("0.45"),)))

    assert result.yield_level is YieldLevel.LOW
    assert result.removal_detail.basis is RemovalBasis.CAP
    assert result.removal.value == 55


def test_the_predecessor_credit_is_area_weighted_across_predecessors() -> None:
    peas = predecessor("201", "KÖRNERERBSEN", "0.75")
    maize = predecessor("105", "KÖRNERMAIS", "0.25")

    result = row(plot(harvests=(harvest("0.45"),), predecessors=(peas, maize)))

    assert result.credit.value == 15
    assert [p.credit for p in result.credit_parts] == [20, 0]
    assert result.allowed.value == 40


def test_luzerne_credit_follows_the_dry_matter_harvested() -> None:
    cuts = (
        harvest("10", product="forage", moisture="70"),
        harvest("10", product="forage", moisture="75"),
    )
    luzerne = predecessor("635", "LUZERNE", "1", *cuts)

    result = row(plot(harvests=(harvest("0.45"),), predecessors=(luzerne,)))

    assert result.credit.value == 20
    (part,) = result.credit_parts
    assert (part.basis, part.dry_matter_t_per_ha) == (CreditBasis.DRY_MATTER, Decimal("5.5"))
    assert part.label is not None and "< 6 t TM" in part.label


def test_luzerne_without_moisture_green_fallow_and_field_forage_need_details() -> None:
    luzerne = predecessor("635", "LUZERNE", "1", harvest("10", product="forage"))
    fallow = predecessor("771", "GRÜNBRACHE")
    forage = predecessor("679", "SONSTIGES FELDFUTTER")

    for before in (luzerne, fallow, forage):
        result = row(plot(harvests=(harvest("0.45"),), predecessors=(before,)))
        assert result.credit.value is None
        assert result.missing == (MissingItem(Missing.PREDECESSOR_DETAILS, plot_id=before.plot_id),)


def test_a_staying_fallow_gets_no_credit_and_cap_zero() -> None:
    fallow = plot("771", "GRÜNBRACHE", predecessors=(predecessor("771", "GRÜNBRACHE"),))

    result = row(fallow)

    assert (result.cap.value, result.credit.value, result.removal.value) == (Decimal(0),) * 3
    assert result.credit_parts[0].basis is CreditBasis.SAME_PERENNIAL
    assert result.balance_per_ha.value == 0


def test_a_cover_crop_keeps_the_credit_open() -> None:
    sowing = uuid.uuid4()

    result = row(plot(harvests=(harvest("0.45"),), cover_crops=(sowing,)))

    assert result.credit.value is None
    assert MissingItem(Missing.COVER_CROP, operation_id=sowing) in result.missing


def test_fertilisers_without_legal_factor_count_with_their_own_available_n() -> None:
    result = row(plot(fertilisations=(fertilised(PELLETS, "300", FertilisationUnit.KG_PER_HA),)))

    (part,) = result.applied_parts
    assert part.basis is AppliedBasis.FARM_INPUT
    assert result.applied.value == Decimal("19.5")


def test_fertilisations_missing_what_the_balance_needs_are_listed() -> None:
    uncategorised = replace(MANURE, id=uuid.uuid4(), category=None)
    no_input = fertilised(None, "10", FertilisationUnit.T_PER_HA)
    no_amount = fertilised(MANURE, None, FertilisationUnit.T_PER_HA)
    wrong_unit = fertilised(MANURE, "10", FertilisationUnit.M3_PER_HA)

    result = row(
        plot(
            harvests=(harvest("0.45"),),
            fertilisations=(
                no_input,
                no_amount,
                fertilised(uncategorised, "10", FertilisationUnit.T_PER_HA),
                wrong_unit,
            ),
        )
    )

    assert result.applied.value is None and result.balance_per_ha.value is None
    assert set(result.missing) == {
        MissingItem(Missing.FERTILISER, no_input.operation_id, no_input.task_id),
        MissingItem(Missing.AMOUNT, no_amount.operation_id, no_amount.task_id),
        MissingItem(Missing.FERTILISER_CATEGORY, farm_input_id=uncategorised.id),
        MissingItem(Missing.UNIT_MISMATCH, wrong_unit.operation_id, wrong_unit.task_id),
    }


def test_applying_more_than_the_cap_less_the_credit_is_exceeded_by_the_difference() -> None:
    result = row(
        plot(
            harvests=(harvest("0.45"),),
            fertilisations=(fertilised(MANURE, "30", FertilisationUnit.T_PER_HA),),
        )
    )

    # Ölkürbis niedrig, Tab. 2: 55; applied 30 * 5 * 0.91 * 0.5 = 68.25
    assert result.allowed.value == 55
    assert result.exceeded_by == Decimal("13.25")


def test_landscape_elements_are_listed_but_not_balanced() -> None:
    result = row(plot("360", "GLÖZ HECKE / UFERGEHÖLZ"))

    assert result.excluded
    assert result.missing == ()
    assert result.land_use_citation is not None


def test_what_was_applied_on_an_excluded_plot_is_kept() -> None:
    spread = fertilised(MANURE, "10", FertilisationUnit.T_PER_HA)
    result = row(plot("661", "SONSTIGE ACKERFLÄCHEN", fertilisations=(spread,)))

    assert result.excluded and result.cap.value is None
    # 10 t * 5 kg N/t * 0.91 * 0.5
    assert result.applied.value == Decimal("22.75")
    assert [p.fertilisation for p in result.applied_parts] == [spread]


def test_unmapped_and_unlisted_land_uses_say_why_there_is_no_cap() -> None:
    mixture = row(plot("638", "WICKEN - GETREIDE GEMENGE"))
    unknown = row(plot("999", "UNBEKANNT"))

    assert mixture.cap.missing == (MissingItem(Missing.CROP_NOT_LISTED),)
    assert unknown.cap.missing == (MissingItem(Missing.LAND_USE),)
    # The predecessor credit does not depend on the crop.
    assert mixture.credit.value == 0


def test_lentils_take_the_cap_from_the_ama_list_and_are_balanced_against_it() -> None:
    lentils = plot("627", "SOMMERLINSEN", harvests=(harvest("0.7"),))

    standard = row(replace(lentils, kg_number=OTHER_KG))
    anlage5 = row(lentils)

    assert standard.cap.value == 60 and anlage5.cap.value == 50
    assert standard.cap.citation is not None and standard.cap.citation.source.id == "ama_dw"
    assert standard.removal.value == 60 and standard.removal_detail.basis is RemovalBasis.CAP


def test_a_harvest_year_without_rules_is_not_assessed() -> None:
    (result,) = build(rules_for(2022), [wheat()]).rows

    assert result.cap.value is None and result.balance_per_ha.value is None
    assert MissingItem(Missing.RULES) in result.missing


def test_rows_run_by_field_and_plot_number() -> None:
    second = replace(plot(), field_number=2)
    first = replace(plot(), field_number=1, number=2)

    rows = build(RULES, [second, first]).rows

    assert [(r.plot.field_number, r.plot.number) for r in rows] == [(1, 2), (2, 1)]


# ── What the Farm states on the Plot and in its settings (M2D-2) ───────────


def barley(**changes: Any) -> PlotIn:
    base = plot("111", "SOMMERGERSTE", harvests=(harvest("4.8", moisture="10.5", protein="10.5"),))
    return replace(base, **changes)


def test_field_forage_is_balanced_as_the_chosen_ackerfutter() -> None:
    forage = plot("679", "SONSTIGES FELDFUTTER", harvests=(harvest("8", product="forage"),))

    open_choice = row(forage)
    grassy = row(replace(forage, crop_variant="ackerfutter_graeserbetont"))

    assert MissingItem(Missing.CROP_VARIANT) in open_choice.missing
    # Abschn. VI Tab. 1: gräserbetont 7 to 10.5 t is the middle level, 180 kg N/ha.
    assert (grassy.yield_level, grassy.cap.value) == (YieldLevel.MEDIUM, Decimal(180))
    # Abschn. V Tab. 1: 17 kg N/t.
    assert grassy.removal.value == 136


def test_poppy_takes_the_entered_cap_and_the_legal_removal_factor() -> None:
    poppy = plot("510", "WINTERMOHN", harvests=(harvest("1.2"),))

    open_cap = row(poppy)
    entered = row(replace(poppy, entered_cap=Decimal(80), cap_source="LK Düngeempfehlung"))

    assert MissingItem(Missing.CROP_NOT_LISTED) in open_cap.missing
    assert (entered.crop_basis, entered.cap.value) == (CropBasis.ENTERED_CAP, Decimal(80))
    # Abschn. V Tab. 1: Mohn 100 kg N/t.
    assert entered.removal.value == 120
    assert entered.removal_detail.basis is RemovalBasis.FACTOR


def test_pure_grass_forage_has_its_own_caps() -> None:
    grass = plot("637", "FUTTERGRÄSER", harvests=(harvest("13", product="forage"),))

    result = row(replace(grass, crop_variant="ackerfutter_graeserrein"))

    # Abschn. VI Tab. 1: Gräserreinbestände > 12 t: 210; Abschn. V: 17 kg N/t.
    assert (result.yield_level, result.cap.value) == (YieldLevel.HIGH1, Decimal(210))
    assert result.removal.value == 221


def test_a_chosen_crop_variant_decides_the_crop() -> None:
    open_choice = row(barley())
    malting = row(barley(crop_variant="sommerbraugerste"))
    elsewhere = row(barley(crop_variant="weizen_lt14"))

    assert MissingItem(Missing.CROP_VARIANT) in open_choice.missing
    assert malting.crop is not None and malting.crop.key == "sommerbraugerste"
    assert malting.crop_basis is CropBasis.CHOSEN
    # 4.8 t * 14.8 kg N/t (malting barley column, 10.5 % RP, 12 % moisture)
    assert malting.removal.value == Decimal("71.04")
    # A variant of another Land Use is ignored.
    assert MissingItem(Missing.CROP_VARIANT) in elsewhere.missing


def test_a_chosen_yield_level_replaces_the_yields_band() -> None:
    chosen = row(wheat(chosen_level=YieldLevel.MEDIUM, chosen_level_reason="Mittel 2021-2025"))
    derived = row(wheat())
    unexplained = row(wheat(chosen_level=YieldLevel.MEDIUM))

    assert (derived.yield_level, derived.yield_level_basis) == (YieldLevel.LOW, LevelBasis.YIELD)
    assert (chosen.yield_level, chosen.yield_level_basis) == (YieldLevel.MEDIUM, LevelBasis.CHOSEN)
    assert chosen.cap.value == 130
    # Without a reason the choice does not count yet.
    assert (unexplained.yield_level, unexplained.yield_level_basis) == (
        YieldLevel.LOW,
        LevelBasis.YIELD,
    )


def test_a_chosen_yield_level_gives_a_cap_without_a_harvest() -> None:
    result = row(
        wheat(
            harvests=(),
            crop_variant="weizen_lt14",
            chosen_level=YieldLevel.LOW,
            chosen_level_reason="Trockenjahr",
        )
    )

    assert result.cap.value == 95
    assert result.removal.value is None


def test_below_ackerzahl_30_the_yield_gives_at_most_mittel() -> None:
    high = (harvest("8", moisture="13", protein="12"),)

    poor = row(wheat(harvests=high, ackerzahl=25))
    unknown = row(wheat(harvests=high))
    good = row(wheat(harvests=high, ackerzahl=55))

    assert (poor.yield_level, poor.yield_level_basis) == (YieldLevel.MEDIUM, LevelBasis.ACKERZAHL)
    assert poor.cap.value == 130
    assert (unknown.yield_level, unknown.yield_level_unverified) == (YieldLevel.HIGH2, True)
    assert (good.yield_level, good.yield_level_unverified) == (YieldLevel.HIGH2, False)


def test_the_soy_cap_follows_the_footnote_condition() -> None:
    soy = plot("308", "SOJABOHNEN", harvests=(harvest("2.5"),))

    assert row(soy).cap.value == 0
    conditional = row(replace(soy, legume_cap_condition=True))
    assert conditional.cap.value == 50
    assert conditional.cap.citation is not None
    assert conditional.cap.citation.ref.endswith("Fußnote 1")


def test_a_crop_the_napv_does_not_list_is_balanced_against_the_entered_cap() -> None:
    mixture = plot("638", "WICKEN - GETREIDE GEMENGE", harvests=(harvest("1.2"),))

    result = row(replace(mixture, entered_cap=Decimal(40), cap_source="LK NÖ Düngeempfehlung"))

    assert result.crop_basis is CropBasis.ENTERED_CAP
    assert result.cap.value == 40
    assert result.cap.citation is not None and result.cap.citation.ref == "LK NÖ Düngeempfehlung"
    assert result.removal.value == 40 and result.removal_detail.basis is RemovalBasis.CAP

    # Without its source the cap does not count yet.
    unsourced = row(replace(mixture, entered_cap=Decimal(40)))
    assert MissingItem(Missing.CROP_NOT_LISTED) in unsourced.missing
    assert unsourced.cap.value is None
    assert result.missing == ()


def test_a_cover_crop_up_to_60_percent_legumes_keeps_the_main_crops_credit() -> None:
    peas = predecessor("201", "KÖRNERERBSEN")
    sowing = uuid.uuid4()
    base = plot(harvests=(harvest("0.45"),), predecessors=(peas,), cover_crops=(sowing,))

    open_question = row(base)
    few_legumes = row(replace(base, cover_crop_credit=CoverCropCredit.NONE))
    worked_in = row(replace(base, cover_crop_credit=CoverCropCredit.UNUSED_OVER_60))

    assert MissingItem(Missing.COVER_CROP, operation_id=sowing) in open_question.missing
    assert few_legumes.credit.value == 20 and few_legumes.missing == ()
    # Peas 20 plus an unused cover crop with more than 60 % legumes 20.
    assert worked_in.credit.value == 40
    assert worked_in.credit_parts[-1].basis is CreditBasis.COVER_CROP


def test_a_chosen_predecessor_class_replaces_what_cannot_be_derived() -> None:
    fallow = predecessor("771", "GRÜNBRACHE")
    sowing = uuid.uuid4()

    result = row(
        plot(
            harvests=(harvest("0.45"),),
            predecessors=(fallow,),
            cover_crops=(sowing,),
        )
    )
    chosen = row(
        replace(
            plot(harvests=(harvest("0.45"),), predecessors=(fallow,), cover_crops=(sowing,)),
            predecessor_class="gruenbrache_mehrj_10_60",
        )
    )

    assert result.credit.value is None
    assert chosen.credit.value == 30
    (part,) = chosen.credit_parts
    assert (part.basis, part.predecessor) == (CreditBasis.CHOSEN, None)
    assert chosen.missing == ()


def test_irrigation_must_be_stated_and_is_not_assessed_yet() -> None:
    p = plot(harvests=(harvest("0.45"),))

    unstated = build(RULES, [p], Settings(irrigates=None)).rows[0]
    irrigated = build(RULES, [p], Settings(irrigates=True)).rows[0]
    dry = build(RULES, [p], Settings(irrigates=False)).rows[0]

    assert unstated.allowed.value is None and unstated.balance_per_ha.value is None
    assert MissingItem(Missing.IRRIGATION_UNSTATED) in unstated.missing
    assert MissingItem(Missing.IRRIGATION) in irrigated.missing
    assert unstated.cap.value == dry.cap.value == 55
    assert dry.allowed.value == 55


# ── ÖPUL 16 carry-over and the soybean rule (M2D-3) ────────────────────────

GWA = Settings(oepul16=True, oepul16_factor=Decimal("0.8"))
MINERAL = Fertiliser(
    id=uuid.uuid4(),
    name="Kalkammonsalpeter",
    category=FertiliserCategory.MINERAL,
    unit=FarmInputUnit.HUNDRED_KG,
    total_n=Decimal(10),
    available_n=None,
    value_source=ValueSource.MANUFACTURER,
)


def maize_2025(applied_kg: str = "1200") -> PlotIn:
    """The worked example: Körnermais 9 t, Vorfrucht Ackerbohne, 120 kg N → balance +27.5.
    Its own carry-over from the year before is 0."""
    base = plot(
        "105",
        "KÖRNERMAIS",
        predecessors=(predecessor("202", "ACKERBOHNEN"),),
        harvests=(harvest("9"),),
        fertilisations=(fertilised(MINERAL, applied_kg, FertilisationUnit.KG_PER_HA),),
    )
    return replace(base, starting_carry=Decimal(0))


def year_before(*plots: PlotIn, settings: Settings = GWA, year: int = 2025) -> PreviousYear:
    rules = rules_for(year)
    rows = build(rules, plots, settings).rows
    return PreviousYear(rules, settings, {r.plot.id: r for r in rows})


def after(*earlier: tuple[PlotIn, str], **changes: Any) -> PlotIn:
    """A 2026 wheat Plot on the ground of `earlier` Plots, with the share each covers."""
    predecessors = tuple(
        Predecessor(
            p.id, 2025, p.field_number, p.number, p.land_use_code, p.land_use_name, Decimal(share)
        )
        for p, share in earlier
    )
    return replace(wheat(), predecessors=predecessors, **changes)


def test_the_worked_example_carries_80_percent_of_the_balance() -> None:
    maize = maize_2025()
    before = year_before(maize)

    assert before.rows[maize.id].balance_per_ha.value == Decimal("27.5")
    (result,) = build(RULES, [after((maize, "1"))], GWA, before).rows

    assert result.carry_basis is CarryBasis.COMPUTED
    assert result.carry.value == Decimal("22.0")
    assert result.carry_factor == Decimal("0.8")
    # Cap 95 (Tab. 2, niedrig) less credit 0 and carry 22.
    assert result.allowed.value == Decimal("73.0")
    # The carry counts as supply: 22 + 0 + 0 - 67.2.
    assert result.balance_per_ha.value == Decimal("-45.2")


def test_balances_up_to_the_threshold_and_negative_ones_are_not_carried() -> None:
    low, negative = maize_2025("1125"), maize_2025("0")
    before = year_before(low, negative)

    assert before.rows[low.id].balance_per_ha.value == Decimal("20.0")
    for earlier in (low, negative):
        (result,) = build(RULES, [after((earlier, "1"))], GWA, before).rows
        assert result.carry.value == 0


def test_the_carry_is_capped_at_100_and_area_weighted() -> None:
    high, none = maize_2025("3000"), maize_2025("0")
    before = year_before(high, none)

    (result,) = build(RULES, [after((high, "0.6"), (none, "0.2"))], GWA, before).rows

    # min(207.5, 100) * 0.8 = 80 on three quarters of the area, 0 on the rest.
    assert result.carry.value == Decimal(60)
    assert [p.carried for p in result.carry_parts] == [Decimal("80.0"), Decimal(0)]


def test_the_threshold_and_cap_of_the_balances_year_apply() -> None:
    low, high = maize_2025("1125"), maize_2025("3000")
    carried = {}
    for year in (2024, 2025):
        before = year_before(low, high, year=year)
        rows = build(RULES, [after((low, "1")), after((high, "1"))], GWA, before).rows
        carried[year] = tuple(r.carry.value for r in rows)
        assert rows[0].carry_rule is not None
        assert rows[0].carry_rule.carry_cap == (None if year == 2024 else Decimal(100))

    # Balances 20 and 207.5. Until 2024: more than 10 is carried, without a maximum.
    assert carried[2024] == (Decimal("16.0"), Decimal("166.0"))
    # From 2025: more than 20, at most 100.
    assert carried[2025] == (Decimal(0), Decimal("80.0"))


def test_a_starting_value_replaces_the_year_before() -> None:
    (result,) = build(RULES, [after(starting_carry=Decimal(12))], GWA).rows

    assert (result.carry_basis, result.carry.value) == (CarryBasis.STARTING, Decimal(12))


def test_without_the_year_before_and_without_a_starting_value_it_cannot_be_assessed() -> None:
    (result,) = build(RULES, [after()], GWA).rows

    assert result.carry.value is None and result.allowed.value is None
    assert MissingItem(Missing.CARRY_START) in result.missing


def test_no_carry_without_oepul_16_or_outside_its_area() -> None:
    maize = maize_2025("3000")
    before = year_before(maize)

    (off,) = build(RULES, [after((maize, "1"))], Settings(), before).rows
    (outside,) = build(RULES, [after((maize, "1"), kg_number=OTHER_KG)], GWA, before).rows
    (first_year,) = build(
        RULES, [after((maize, "1"))], GWA, year_before(maize, settings=Settings())
    ).rows

    assert (off.carry_basis, off.carry.value) == (CarryBasis.NOT_PARTICIPATING, Decimal(0))
    assert (outside.carry_basis, outside.carry.value) == (CarryBasis.OUTSIDE_AREA, Decimal(0))
    assert first_year.carry_basis is CarryBasis.PREVIOUS_NOT_PARTICIPATING


def test_the_factor_of_the_year_before_must_be_stated() -> None:
    maize = maize_2025()
    before = year_before(maize, settings=Settings(oepul16=True))

    (result,) = build(RULES, [after((maize, "1"))], GWA, before).rows

    assert MissingItem(Missing.OEPUL16_FACTOR) in result.missing


def test_soy_is_balanced_by_demand_under_oepul_16_and_by_55_kg_per_t_otherwise() -> None:
    soy = replace(plot("308", "SOJABOHNEN", harvests=(harvest("2.5"),)), starting_carry=Decimal(0))

    (napv,) = build(RULES, [soy]).rows
    (gwa,) = build(RULES, [soy], GWA).rows

    assert napv.removal.value == Decimal("137.5") and napv.deviations == ()
    assert gwa.removal.value == 0
    assert gwa.removal_detail.basis is RemovalBasis.OEPUL16_DEMAND
    (deviation,) = gwa.deviations
    assert deviation.kind is DeviationKind.OEPUL16_DEMAND
    assert deviation.citation.source.id == "ama_gwa"


def test_balances_above_the_thresholds_carry_notices_never_instructions() -> None:
    (high,) = build(RULES, [maize_2025("1600")], GWA).rows
    (low,) = build(RULES, [maize_2025("1200")], GWA).rows
    (napv,) = build(RULES, [maize_2025("1600")]).rows

    assert high.balance_per_ha.value == Decimal("67.5")
    assert [(n.kind, n.threshold, n.carried) for n in high.notices] == [
        (NoticeKind.CARRY_OVER, Decimal(20), Decimal("54.00")),
        (NoticeKind.AUTUMN_SOWING, Decimal(30), None),
    ]
    assert [n.kind for n in low.notices] == [NoticeKind.CARRY_OVER]
    assert napv.notices == ()
