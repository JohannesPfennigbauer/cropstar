from cropstar_api.crop_plan_suggestions import (
    FromRotation,
    FromSuccessor,
    Rotation,
    Suggestion,
    frequent_successors,
    successor_counts,
    suggest,
)

# Kleegras, Kleegras, Weizen, Soja, Roggen, Hafer
CLOVER, WHEAT, SOY, RYE, OATS, MAIZE, BARLEY = "c", "w", "s", "r", "o", "m", "b"
MAIN = Rotation("main", "Hauptfolge", (CLOVER, CLOVER, WHEAT, SOY, RYE, OATS))
YEARS = [2027, 2028, 2029]


def codes(suggestions: list[Suggestion]) -> list[str]:
    return [s.land_use_code for s in suggestions]


def test_the_rotation_continues_from_the_plots_land_use_and_says_so() -> None:
    result = suggest([CLOVER, WHEAT], YEARS, {}, MAIN, {})

    assert codes(result) == [SOY, RYE, OATS]
    assert result[0].origin == FromRotation("main", "Hauptfolge", 4)
    assert [s.harvest_year for s in result] == YEARS


def test_the_rotation_wraps_around() -> None:
    assert codes(suggest([RYE, OATS], YEARS, {}, MAIN, {})) == [CLOVER, CLOVER, WHEAT]


def test_a_land_use_twice_in_the_rotation_is_placed_by_the_lineage() -> None:
    first_year = suggest([OATS, CLOVER], YEARS, {}, MAIN, {})
    second_year = suggest([OATS, CLOVER, CLOVER], YEARS, {}, MAIN, {})

    assert codes(first_year) == [CLOVER, WHEAT, SOY]
    assert codes(second_year) == [WHEAT, SOY, RYE]


def test_planned_years_continue_the_chain_and_are_not_suggested() -> None:
    result = suggest([CLOVER, WHEAT], YEARS, {2027: RYE}, MAIN, {})

    assert [(s.harvest_year, s.land_use_code) for s in result] == [(2028, OATS), (2029, CLOVER)]


def test_outside_the_rotation_the_most_frequent_successor_leads_back_into_it() -> None:
    successors = successor_counts([(MAIZE, RYE), (MAIZE, RYE), (MAIZE, BARLEY)])

    result = suggest([MAIZE], YEARS, {}, MAIN, successors)

    assert codes(result) == [RYE, OATS, CLOVER]
    assert result[0].origin == FromSuccessor(MAIZE, 2)
    assert isinstance(result[1].origin, FromRotation)


def test_without_a_rotation_or_a_known_successor_later_years_stay_open() -> None:
    successors = successor_counts([(MAIZE, BARLEY)])

    assert codes(suggest([MAIZE], YEARS, {}, None, successors)) == [BARLEY]
    assert suggest([WHEAT], YEARS, {}, None, successors) == []


def test_successors_are_listed_most_frequent_first() -> None:
    successors = successor_counts([(WHEAT, SOY), (WHEAT, OATS), (WHEAT, SOY), (WHEAT, BARLEY)])

    assert frequent_successors(successors, WHEAT) == [(SOY, 2), (BARLEY, 1), (OATS, 1)]
    assert frequent_successors(successors, MAIZE) == []
