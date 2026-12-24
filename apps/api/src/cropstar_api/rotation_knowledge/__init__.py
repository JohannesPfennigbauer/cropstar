"""Rotation knowledge: Rotation Breaks per crop, Rotation Notes on one crop or Land Use
Category following another, and the Base Sequence of a crop, each with its source.

The values live in the CSV files of this package; a changed value is a data change that shows
up in review. `notes_for` says which of them apply to a Land Use planned in a Harvest Year on a
given ground. Notes describe consequences; they never rate a choice (ADR 0005).

Pure: no database, no Farm.
"""

import csv
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from functools import cache
from importlib.resources import files

from cropstar_api.land_use import LandUseCategory, land_use_category


@dataclass(frozen=True)
class Source:
    id: str
    # As tooltips name it; the full citation stands in the page's source list.
    short: str
    citation: str
    url: str
    retrieved_on: str


@dataclass(frozen=True)
class Break:
    key: str
    name_de: str
    name_en: str
    # Harvest Years between two cultivations, exclusive; a source's span keeps both ends.
    min_years_between: int
    max_years_between: int
    source_id: str
    ref: str


@dataclass(frozen=True)
class PairNote:
    # A crop key or a Land Use Category, for the year before and the year in question.
    preceding: str
    following: str
    text_de: str
    text_en: str
    source_id: str
    ref: str


@dataclass(frozen=True)
class Reference:
    """The reference Crop Values of one crop; None where no source gives one."""

    key: str
    name_de: str
    name_en: str
    n_min: int | None
    n_max: int | None
    n_source_id: str | None
    n_ref: str
    margin: Decimal | None
    margin_source_id: str | None
    margin_ref: str


@dataclass(frozen=True)
class SequenceStep:
    """One step of a Base Sequence: how often, and in which calendar weeks."""

    operation_type: str
    min_count: int
    max_count: int
    # Calendar year of the weeks minus the Harvest Year: -1 is the autumn before.
    year_offset: int
    week_from: int
    week_to: int
    # A field of the Planned Details and its value, e.g. ("purpose", "main_crop").
    detail: tuple[str, str] | None
    # Where the count and the weeks come from; "praxis" marks a value no literature gives.
    count_source_id: str
    week_source_id: str
    ref: str


# The source id of a value the Farm entered itself.
OWN = "own"


@dataclass(frozen=True)
class Knowledge:
    # AMA code → crop key, and crop key → family key.
    crop_of: dict[str, str] = field(default_factory=dict)
    family_of: dict[str, str] = field(default_factory=dict)
    breaks: dict[str, Break] = field(default_factory=dict)
    pair_notes: dict[tuple[str, str], tuple[PairNote, ...]] = field(default_factory=dict)
    sources: dict[str, Source] = field(default_factory=dict)
    # AMA code → the key of its Crop Values where that is not the crop.
    value_key_of: dict[str, str] = field(default_factory=dict)
    values: dict[str, Reference] = field(default_factory=dict)
    # AMA code → the key of its Base Sequence, and the steps of each.
    sequence_of: dict[str, str] = field(default_factory=dict)
    sequences: dict[str, tuple[SequenceStep, ...]] = field(default_factory=dict)

    def base_sequence(self, land_use_code: str) -> tuple[SequenceStep, ...]:
        return self.sequences.get(self.sequence_of.get(land_use_code, ""), ())

    def value_key(self, land_use_code: str) -> str | None:
        return self.value_key_of.get(land_use_code) or self.crop_of.get(land_use_code)


@dataclass(frozen=True)
class BreakNote:
    """The Land Use returns within its Rotation Break: the break and when it last grew."""

    rule: Break
    last_year: int


@dataclass(frozen=True)
class CategoryNote:
    rule: PairNote


Note = BreakNote | CategoryNote


def notes_for(
    knowledge: Knowledge,
    history: Sequence[tuple[int, str]],
    year: int,
    land_use_code: str,
    category_of: Callable[[str], LandUseCategory] = land_use_category,
    *,
    break_years: int | None = None,
) -> list[Note]:
    """The notes that apply to `land_use_code` planned for `year`.

    `history` is what grew or is planned on the ground before `year`, as (Harvest Year, AMA
    code), in any order. A break applies while the crop, or its family, grew fewer years ago
    than the upper end of its break; a pair note when the Land Use of the year before is the
    preceding crop or of the preceding category. `break_years` is the Farm's own value and
    replaces the crop's break.
    """
    notes: list[Note] = []
    crop = knowledge.crop_of.get(land_use_code)
    if crop is not None:
        family = knowledge.family_of.get(crop)
        own = None if break_years is None else _own_break(knowledge, crop, crop, break_years)
        for key, of, rule in (
            (crop, knowledge.crop_of.get, own or knowledge.breaks.get(crop)),
            (
                family,
                lambda c: _family(knowledge, c),
                knowledge.breaks.get(family) if family else None,
            ),
        ):
            if rule is None:
                continue
            last = _last_year(history, year, of, key)
            if last is not None and year - last - 1 < rule.max_years_between:
                notes.append(BreakNote(rule, last))
    before = next((code for y, code in history if y == year - 1), None)
    if before is not None:
        for preceding in _keys(knowledge, before, category_of):
            for following in _keys(knowledge, land_use_code, category_of):
                notes.extend(
                    CategoryNote(p) for p in knowledge.pair_notes.get((preceding, following), ())
                )
    return notes


def _own_break(knowledge: Knowledge, crop: str, key: str, years: int) -> Break:
    reference = knowledge.breaks.get(crop) or knowledge.values.get(crop)
    name_de = reference.name_de if reference else crop
    name_en = reference.name_en if reference else crop
    return Break(key, name_de, name_en, years, years, OWN, "")


def _keys(
    knowledge: Knowledge, code: str, category_of: Callable[[str], LandUseCategory]
) -> list[str]:
    """What a pair note can name a Land Use by: its crop, then its category."""
    crop = knowledge.crop_of.get(code)
    return [key for key in (crop, category_of(code).value) if key]


def _last_year(
    history: Sequence[tuple[int, str]],
    year: int,
    key_of: Callable[[str], str | None],
    key: str | None,
) -> int | None:
    """The last Harvest Year before `year` in which a crop with `key` grew."""
    return max((y for y, code in history if y < year and key_of(code) == key), default=None)


def _family(knowledge: Knowledge, code: str) -> str | None:
    crop = knowledge.crop_of.get(code)
    return knowledge.family_of.get(crop) if crop else None


@cache
def knowledge() -> Knowledge:
    """The shipped rotation knowledge."""
    crops = _table("crops.csv")
    return Knowledge(
        crop_of={row["ama_code"]: row["crop"] for row in crops},
        family_of={row["crop"]: row["family"] for row in crops if row["family"]},
        value_key_of={row["ama_code"]: row["value_key"] for row in crops if row["value_key"]},
        values={row["key"]: _reference(row) for row in _table("values.csv")},
        breaks={
            row["key"]: Break(
                key=row["key"],
                name_de=row["name_de"],
                name_en=row["name_en"],
                min_years_between=int(row["min_years_between"]),
                max_years_between=int(row["max_years_between"] or row["min_years_between"]),
                source_id=row["source"],
                ref=row["ref"],
            )
            for row in _table("breaks.csv")
        },
        pair_notes=_pair_notes(_table("notes.csv")),
        sequence_of={row["ama_code"]: row["sequence"] for row in _table("sequence_crops.csv")},
        sequences=_sequences(_table("sequences.csv")),
        sources={
            row["id"]: Source(
                row["id"], row["short"], row["citation"], row["url"], row["retrieved_on"]
            )
            for row in _table("sources.csv")
        },
    )


def _reference(row: dict[str, str]) -> Reference:
    return Reference(
        key=row["key"],
        name_de=row["name_de"],
        name_en=row["name_en"],
        n_min=int(row["n_min"]) if row["n_min"] else None,
        n_max=int(row["n_max"]) if row["n_max"] else None,
        n_source_id=row["n_source"] or None,
        n_ref=row["n_ref"],
        margin=Decimal(row["margin"]) if row["margin"] else None,
        margin_source_id=row["margin_source"] or None,
        margin_ref=row["margin_ref"],
    )


def _sequences(rows: Sequence[dict[str, str]]) -> dict[str, tuple[SequenceStep, ...]]:
    sequences: dict[str, tuple[SequenceStep, ...]] = {}
    for row in rows:
        detail = row["detail"].split("=", 1) if row["detail"] else None
        step = SequenceStep(
            operation_type=row["operation_type"],
            min_count=int(row["min_count"]),
            max_count=int(row["max_count"]),
            year_offset=int(row["year_offset"]),
            week_from=int(row["week_from"]),
            week_to=int(row["week_to"]),
            detail=(detail[0], detail[1]) if detail else None,
            count_source_id=row["count_source"],
            week_source_id=row["week_source"],
            ref=row["ref"],
        )
        sequences[row["sequence"]] = (*sequences.get(row["sequence"], ()), step)
    return sequences


def _pair_notes(rows: Sequence[dict[str, str]]) -> dict[tuple[str, str], tuple[PairNote, ...]]:
    notes: dict[tuple[str, str], tuple[PairNote, ...]] = {}
    for row in rows:
        note = PairNote(
            preceding=row["preceding"],
            following=row["following"],
            text_de=row["note_de"],
            text_en=row["note_en"],
            source_id=row["source"],
            ref=row["ref"],
        )
        key = (note.preceding, note.following)
        notes[key] = (*notes.get(key, ()), note)
    return notes


def _table(name: str) -> tuple[dict[str, str], ...]:
    text = (files("cropstar_api.rotation_knowledge") / name).read_text("utf-8")
    return tuple(csv.DictReader(line for line in text.splitlines() if not line.startswith("#")))
