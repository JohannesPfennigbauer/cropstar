import uuid
from collections import Counter
from decimal import Decimal

from cropstar_api.crop_values import FarmValues, Override
from cropstar_api.rotation_insight import (
    Followed,
    Grown,
    New,
    PlacedNote,
    candidates,
    facts,
    margin_summary,
    step_notes,
)
from cropstar_api.rotation_knowledge import BreakNote, knowledge

# Real AMA codes, so the shipped reference data applies.
RYE, SUNFLOWER, SOY, PEA, FABA, WHEAT, WINTER_BARLEY = (
    "142",
    "307",
    "308",
    "201",
    "202",
    "138",
    "110",
)
NAMES = {
    RYE: "Winterroggen",
    SUNFLOWER: "Sonnenblumen",
    SOY: "Sojabohnen",
    PEA: "Körnererbsen",
    FABA: "Ackerbohnen",
    WHEAT: "Weizen",
}


def test_candidates_come_from_habit_first_and_new_crops_only_when_asked() -> None:
    grown = Counter({RYE: 3, SUNFLOWER: 1, SOY: 1})
    successors = {RYE: Counter({SOY: 2})}
    known = knowledge()

    habit = candidates(RYE, grown, successors, known, NAMES, include_new=False)
    all_of_them = candidates(RYE, grown, successors, known, NAMES, include_new=True)

    assert habit == [(SOY, Followed(RYE, 2)), (RYE, Grown(3)), (SUNFLOWER, Grown(1))]
    assert all_of_them[: len(habit)] == habit
    assert {code for code, reason in all_of_them if isinstance(reason, New)} == {PEA, FABA, WHEAT}


def test_the_value_of_a_variety_wins_over_the_crops_and_the_crops_over_the_reference() -> None:
    known = knowledge()
    seed = uuid.uuid4()
    values = FarmValues(
        crops={"soy": Override(gross_margin_eur_ha=Decimal(800), n_effect_kg_ha=Decimal(10))},
        seeds={seed: Override(gross_margin_eur_ha=Decimal(900))},
    )

    reference = facts(known, FarmValues(), SOY)
    crop = facts(known, values, SOY)

    assert reference.margin == Decimal("947.34")
    assert (reference.n_min, reference.n_max) == (Decimal(0), Decimal(0))
    assert (crop.margin, crop.n_min, crop.n_max) == (Decimal(800), Decimal(10), Decimal(10))
    assert values.for_code(known, SOY, seed).gross_margin_eur_ha == 900
    # What the variety does not state, it takes from the crop.
    assert values.for_code(known, SOY, seed).n_effect_kg_ha == 10


def test_barley_forms_have_their_own_margin_and_missing_values_stay_missing() -> None:
    known = knowledge()

    assert facts(known, FarmValues(), WINTER_BARLEY).margin == Decimal("280.28")
    assert facts(known, FarmValues(), WINTER_BARLEY).n_min is None
    summary = margin_summary(known, FarmValues(), [SOY, "771"])

    assert (summary.average, summary.known, summary.count) == (Decimal("947.34"), 1, 2)


def break_years(notes: list[PlacedNote]) -> list[tuple[int, int | None]]:
    return [
        (n.note.rule.min_years_between, n.between) for n in notes if isinstance(n.note, BreakNote)
    ]


def test_appending_looks_back_only_and_replacing_looks_round_the_rotation() -> None:
    known = knowledge()
    rotation = [SUNFLOWER, RYE]

    appended = step_notes(known, FarmValues(), [RYE], 1, SUNFLOWER)
    replaced = step_notes(known, FarmValues(), rotation, 1, SUNFLOWER)

    assert break_years(appended) == []
    # Sunflowers every year: the one before has none between.
    assert break_years(replaced) == [(6, 0)]
    # A lone crop repeats yearly, so its own break applies to it.
    assert break_years(step_notes(known, FarmValues(), [SUNFLOWER], 0, SUNFLOWER)) == [(6, 0)]


def test_the_farms_own_break_replaces_the_reference() -> None:
    known = knowledge()
    values = FarmValues(crops={"pea": Override(break_years=2)})

    reference = step_notes(known, FarmValues(), [PEA, RYE, RYE], 3, PEA)
    own = step_notes(known, values, [PEA, RYE, RYE], 3, PEA)
    too_soon = step_notes(known, values, [PEA, RYE], 2, PEA)

    assert break_years(reference) == [(6, 2)]
    assert own == []
    assert break_years(too_soon) == [(2, 1)]
    assert isinstance(too_soon[0].note, BreakNote)
    assert too_soon[0].note.rule.source_id == "own"
