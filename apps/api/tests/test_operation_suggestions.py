import uuid
from datetime import date

from cropstar_api.operation_suggestions import (
    PastOperation,
    PastPlot,
    SuggestedOperation,
    from_base_sequence,
    from_history,
    representative,
    uncovered,
)
from cropstar_api.rotation_knowledge import SequenceStep


def past(year: int, number: int, area: float, *operations: PastOperation) -> PastPlot:
    return PastPlot(uuid.uuid4(), year, 7, number, area, operations)


SEEDING = PastOperation(
    "sowing",
    {"type": "sowing", "purpose": "main_crop", "farm_input_id": "old", "note": "nass"},
    date(2024, 10, 3),
)
HARVEST = PastOperation(
    "harvest",
    {"type": "harvest", "product": "grain", "yield_t_per_ha": 4.2},
    date(2025, 7, 16),
)


def test_the_largest_plot_of_the_latest_year_with_recorded_work_stands_for_the_crop() -> None:
    older = past(2024, 1, 20.0, SEEDING)
    small = past(2025, 1, 1.0, SEEDING)
    large = past(2025, 2, 3.0, SEEDING)
    nothing_recorded = past(2026, 3, 9.0)
    later = past(2027, 4, 9.0, SEEDING)

    assert representative([older, small, large, nothing_recorded, later], 2027) == large
    assert representative([nothing_recorded], 2027) is None


def test_history_comes_back_in_the_same_weeks_without_that_year_s_results() -> None:
    season = from_history(past(2025, 2, 3.0, SEEDING, HARVEST), 2027, usable_inputs=set())

    assert [(s.operation_type, s.planned_week) for s in season] == [
        # KW 40 of the autumn before, KW 29 of the harvest year.
        ("sowing", date(2026, 9, 28)),
        ("harvest", date(2027, 7, 19)),
    ]
    assert [s.planned_details for s in season] == [
        {"type": "sowing", "purpose": "main_crop"},
        {"type": "harvest", "product": "grain"},
    ]


def step(operation: str, low: int, high: int, year: int, start: int, end: int) -> SequenceStep:
    return SequenceStep(operation, low, high, year, start, end, None, "s", "s", "p. 1")


def test_a_base_sequence_suggests_each_step_s_lower_count_within_its_weeks() -> None:
    season = from_base_sequence(
        [
            step("tillage", 1, 3, -1, 32, 40),
            step("mechanical_weed_control", 2, 3, 0, 10, 18),
            step("mulching", 0, 1, 0, 20, 30),
        ],
        2027,
    )

    assert [(s.operation_type, s.planned_week.isocalendar()[:2]) for s in season] == [
        ("tillage", (2026, 36)),
        ("mechanical_weed_control", (2027, 12)),
        ("mechanical_weed_control", (2027, 16)),
    ]
    assert all(s.planned_details is None for s in season)


def test_operations_cover_the_suggestion_of_their_type_nearest_in_time() -> None:
    first = SuggestedOperation("tillage", date(2026, 9, 7), None)
    second = SuggestedOperation("tillage", date(2027, 3, 1), None)
    sowing = SuggestedOperation("sowing", date(2027, 3, 8), None)

    assert uncovered([first, second, sowing], [("tillage", date(2027, 2, 22))]) == [first, sowing]
    # More than suggested, or a type not in the season: the season is the farmer's own.
    assert uncovered([sowing], [("sowing", None), ("sowing", None)]) == []
    assert uncovered([sowing], [("mulching", date(2027, 5, 3))]) == []
