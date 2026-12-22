from pydantic import TypeAdapter

from cropstar_api.land_use import LandUseCategory, land_use_names
from cropstar_api.operation_details import OperationDetails
from cropstar_api.rotation_knowledge import (
    Break,
    BreakNote,
    CategoryNote,
    Knowledge,
    PairNote,
    knowledge,
    notes_for,
)

PEA, FABA, OATS, WHEAT = "pea-code", "faba-code", "oats-code", "wheat-code"
CATEGORY = {
    PEA: LandUseCategory.LEGUMES,
    FABA: LandUseCategory.LEGUMES,
    OATS: LandUseCategory.CEREALS,
    WHEAT: LandUseCategory.CEREALS,
}


def rule(key: str, years: int, up_to: int | None = None) -> Break:
    return Break(key, key, key, years, up_to or years, "src", "S. 1")


GRAIN_AFTER_GRAIN = PairNote("cereals", "cereals", "Getreide nach Getreide", "", "src", "S. 2")
PEA_AFTER_OATS = PairNote("oats", "pea", "Erbse nach Hafer", "", "src", "S. 3")
KNOWLEDGE = Knowledge(
    crop_of={PEA: "pea", FABA: "faba_bean", OATS: "oats", WHEAT: "wheat"},
    family_of={"pea": "grain_legumes", "faba_bean": "grain_legumes"},
    breaks={
        "pea": rule("pea", 6),
        "oats": rule("oats", 3, 5),
        "grain_legumes": rule("grain_legumes", 3),
    },
    pair_notes={("cereals", "cereals"): (GRAIN_AFTER_GRAIN,), ("oats", "pea"): (PEA_AFTER_OATS,)},
)


def notes(history: list[tuple[int, str]], year: int, code: str) -> list[object]:
    return list(
        notes_for(KNOWLEDGE, history, year, code, lambda c: CATEGORY.get(c, LandUseCategory.OTHER))
    )


def test_a_crop_within_its_break_says_when_it_last_grew() -> None:
    result = notes([(2023, PEA), (2024, OATS), (2025, WHEAT)], 2027, PEA)

    assert BreakNote(rule("pea", 6), 2023) in result


def test_a_break_given_as_a_span_applies_up_to_its_upper_end() -> None:
    assert notes([(2018, OATS)], 2024, OATS) == []
    assert notes([(2019, OATS)], 2024, OATS) == [BreakNote(rule("oats", 3, 5), 2019)]
    assert notes([(2021, OATS)], 2024, OATS) == [BreakNote(rule("oats", 3, 5), 2021)]


def test_a_family_break_counts_related_crops() -> None:
    result = notes([(2025, FABA)], 2027, PEA)

    assert result == [BreakNote(rule("grain_legumes", 3), 2025)]


def test_the_year_before_decides_the_pair_note_by_crop_or_category() -> None:
    assert notes([(2026, OATS)], 2027, WHEAT) == [CategoryNote(GRAIN_AFTER_GRAIN)]
    assert notes([(2026, OATS)], 2027, PEA) == [CategoryNote(PEA_AFTER_OATS)]
    assert notes([(2026, WHEAT)], 2027, PEA) == []
    assert notes([(2025, OATS), (2026, PEA)], 2027, WHEAT) == []


def test_later_years_and_unknown_crops_are_ignored() -> None:
    assert notes([(2028, OATS)], 2027, OATS) == []
    assert notes([(2026, "unknown")], 2027, "other") == []


def test_the_shipped_data_refers_only_to_known_codes_sources_and_keys() -> None:
    shipped = knowledge()
    names = land_use_names()

    assert all(code in names for code in shipped.crop_of)
    keys = set(shipped.crop_of.values()) | set(shipped.family_of.values())
    assert all(key in keys for key in shipped.breaks)
    categories = {category.value for category in LandUseCategory}
    assert all(key in keys | categories for pair in shipped.pair_notes for key in pair)
    assert all(b.min_years_between <= b.max_years_between for b in shipped.breaks.values())
    used = {b.source_id for b in shipped.breaks.values()} | {
        n.source_id for group in shipped.pair_notes.values() for n in group
    }
    assert used <= set(shipped.sources)


def test_every_shipped_base_sequence_makes_valid_operations_from_known_sources() -> None:
    shipped = knowledge()
    names = land_use_names()
    details: TypeAdapter[OperationDetails] = TypeAdapter(OperationDetails)

    assert all(code in names for code in shipped.sequence_of)
    assert set(shipped.sequence_of.values()) == set(shipped.sequences)
    for steps in shipped.sequences.values():
        for step in steps:
            assert step.min_count <= step.max_count
            assert 1 <= step.week_from <= step.week_to <= 52
            assert {step.count_source_id, step.week_source_id} <= set(shipped.sources)
            key, value = step.detail or ("note", "-")
            details.validate_python({"type": step.operation_type, key: value})
