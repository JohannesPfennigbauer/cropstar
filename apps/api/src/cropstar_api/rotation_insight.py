"""What the rotation editor shows: the crops to offer for a year and what a rotation implies.

Pure: no database. Candidates are drawn and ordered by the Farm's habit only (ADR 0005) —
what followed the year before, then what the Farm grows, then, if asked, crops new to it —
never by any Crop Value.
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from cropstar_api import crop_plan_suggestions as suggestions
from cropstar_api.crop_values import FarmValues
from cropstar_api.land_use import LandUseCategory, land_use_category
from cropstar_api.rotation_knowledge import OWN, BreakNote, Knowledge, Note, notes_for

# Land a rotation does not move through.
_NOT_ARABLE = {LandUseCategory.GRASSLAND, LandUseCategory.PERMANENT, LandUseCategory.OTHER}


@dataclass(frozen=True)
class Followed:
    """It followed the crop of the year before on this Farm."""

    after: str
    count: int


@dataclass(frozen=True)
class Grown:
    years: int


@dataclass(frozen=True)
class New:
    pass


Reason = Followed | Grown | New


def candidates(
    previous: str | None,
    years_grown: Counter[str],
    successors: suggestions.Successors,
    known: Knowledge,
    names: Mapping[str, str],
    *,
    include_new: bool,
) -> list[tuple[str, Reason]]:
    """Every crop to offer for a year, in the order it is offered."""
    result: list[tuple[str, Reason]] = []
    listed: set[str] = set()

    def add(code: str, reason: Reason) -> None:
        if code not in listed and code in names and land_use_category(code) not in _NOT_ARABLE:
            result.append((code, reason))
            listed.add(code)

    if previous is not None:
        for code, count in suggestions.frequent_successors(successors, previous):
            add(code, Followed(previous, count))
    for code, years in sorted(years_grown.items(), key=lambda i: (-i[1], names.get(i[0], i[0]))):
        add(code, Grown(years))
    if include_new:
        for code in sorted(known.crop_of, key=lambda c: names.get(c, c)):
            if code not in years_grown:
                add(code, New())
    return result


@dataclass(frozen=True)
class Facts:
    n_min: Decimal | None
    n_max: Decimal | None
    # Source ids with the place in the source; OWN for the Farm's values.
    n_source: tuple[str, str] | None
    margin: Decimal | None
    margin_source: tuple[str, str] | None


def facts(known: Knowledge, values: FarmValues, code: str) -> Facts:
    """The Crop Values of a Land Use, the Farm's own before the reference."""
    key = known.value_key(code)
    reference = known.values.get(key) if key else None
    own = values.for_code(known, code)
    n_min: Decimal | None = None
    n_max: Decimal | None = None
    n_source = margin = margin_source = None
    if own.n_effect_kg_ha is not None:
        n_min = n_max = own.n_effect_kg_ha
        n_source = (OWN, "")
    elif reference and reference.n_min is not None:
        n_min, n_max = Decimal(reference.n_min), Decimal(reference.n_max or reference.n_min)
        n_source = (reference.n_source_id or "", reference.n_ref)
    if own.gross_margin_eur_ha is not None:
        margin, margin_source = own.gross_margin_eur_ha, (OWN, "")
    elif reference and reference.margin is not None:
        margin = reference.margin
        margin_source = (reference.margin_source_id or "", reference.margin_ref)
    return Facts(n_min, n_max, n_source, margin, margin_source)


@dataclass(frozen=True)
class PlacedNote:
    note: Note
    # Harvest Years between the last time and this one; for break notes.
    between: int | None


def step_notes(
    known: Knowledge, values: FarmValues, codes: Sequence[str], position: int, code: str
) -> list[PlacedNote]:
    """The notes `code` would carry as year `position` of the rotation `codes`.

    After the last year, only the years before count. In a place already taken, the rotation
    repeats, so the years before it include the end of the round.
    """
    if position >= len(codes):
        history = list(enumerate(codes))
        year = len(codes)
    else:
        sequence = [*codes[:position], code, *codes[position + 1 :]]
        length = len(sequence)
        # Enough rounds to reach back past any break.
        rounds = 30 // length + 2
        year = rounds * length + position
        history = [(i, sequence[i % length]) for i in range(year)]
    own = values.for_code(known, code)
    return [
        PlacedNote(note, year - note.last_year - 1 if isinstance(note, BreakNote) else None)
        for note in notes_for(
            known,
            history,
            year,
            code,
            break_years=own.break_years,
        )
    ]


@dataclass(frozen=True)
class MarginSummary:
    average: Decimal | None
    known: int
    count: int


def margin_summary(known: Knowledge, values: FarmValues, codes: Sequence[str]) -> MarginSummary:
    """The average margin of the years that have one; how many of the years that is."""
    margins = [m for code in codes if (m := facts(known, values, code).margin) is not None]
    average = sum(margins, Decimal(0)) / len(margins) if margins else None
    return MarginSummary(average, len(margins), len(codes))
