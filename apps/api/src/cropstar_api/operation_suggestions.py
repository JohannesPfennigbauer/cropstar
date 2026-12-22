"""Operation Suggestions for a Plot's season: what the Farm did the last time it grew the Land
Use, else the Base Sequence of the crop. Habit, never quality (ADR 0005).

Pure: no database.
"""

import uuid
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

from cropstar_api.rotation_knowledge import SequenceStep


@dataclass(frozen=True)
class PastOperation:
    operation_type: str
    # Stored details of what was done.
    details: dict[str, Any] | None
    day: date


@dataclass(frozen=True)
class PastPlot:
    plot_id: uuid.UUID
    harvest_year: int
    field_number: int
    number: int
    area_ha: float
    operations: tuple[PastOperation, ...]


@dataclass(frozen=True)
class SuggestedOperation:
    operation_type: str
    planned_week: date
    planned_details: dict[str, Any] | None


def representative(plots: Sequence[PastPlot], harvest_year: int) -> PastPlot | None:
    """Of the latest earlier Harvest Year with recorded work, the largest Plot."""
    earlier = [p for p in plots if p.harvest_year < harvest_year and p.operations]
    if not earlier:
        return None
    latest = max(p.harvest_year for p in earlier)
    return min(
        (p for p in earlier if p.harvest_year == latest),
        key=lambda p: (-p.area_ha, p.field_number, p.number),
    )


def from_history(
    plot: PastPlot, harvest_year: int, usable_inputs: Collection[str]
) -> list[SuggestedOperation]:
    """The Plot's season again, in the same calendar weeks. Results such as yield and notes of
    that year are not part of the plan, nor is seed or fertiliser no longer offered."""
    suggested: list[SuggestedOperation] = []
    for past in plot.operations:
        details = {k: v for k, v in (past.details or {}).items() if k not in _NOT_PLANNED}
        if details.get("farm_input_id") not in (None, *usable_inputs):
            del details["farm_input_id"]
        operation = SuggestedOperation(
            past.operation_type,
            _same_week(past.day, plot.harvest_year, harvest_year),
            details if len(details) > 1 else None,
        )
        if operation not in suggested:
            suggested.append(operation)
    return sorted(suggested, key=lambda s: (s.planned_week, s.operation_type))


def from_base_sequence(
    steps: Sequence[SequenceStep], harvest_year: int
) -> list[SuggestedOperation]:
    """Each step its lower count, spread evenly over its weeks, without Implements."""
    suggested: list[SuggestedOperation] = []
    for step in steps:
        year = harvest_year + step.year_offset
        for i in range(step.min_count):
            week = step.week_from + int(
                (i + 0.5) * (step.week_to - step.week_from) / step.min_count
            )
            details = None
            if step.detail:
                key, value = step.detail
                details = {"type": step.operation_type, key: value}
            suggested.append(SuggestedOperation(step.operation_type, _monday(year, week), details))
    return sorted(suggested, key=lambda s: s.planned_week)


def uncovered(
    suggested: Sequence[SuggestedOperation], planned: Sequence[tuple[str, date | None]]
) -> list[SuggestedOperation]:
    """The Suggestions the Plot's Operations (type, week) do not stand for yet. Each Operation
    stands for the Suggestion of its type nearest in time. Once the Plot plans more of a type
    than suggested, the season is the farmer's own and nothing is suggested."""
    open_ = list(suggested)
    for operation_type, week in sorted(planned, key=lambda p: (p[1] or date.max, p[0])):
        same = [s for s in open_ if s.operation_type == operation_type]
        if not same:
            return []
        open_.remove(min(same, key=lambda s: abs((s.planned_week - week).days) if week else 0))
    return open_


_NOT_PLANNED = ("note", "yield_t_per_ha", "moisture_percent", "crude_protein_percent")


def _monday(year: int, week: int) -> date:
    # A year without a week 53 ends with week 52.
    last = date(year, 12, 28).isocalendar().week
    return date.fromisocalendar(year, min(week, last), 1)


def _same_week(day: date, from_year: int, to_year: int) -> date:
    iso = day.isocalendar()
    return _monday(to_year + iso.year - from_year, iso.week)
